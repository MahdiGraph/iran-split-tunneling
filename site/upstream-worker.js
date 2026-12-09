import { catalogPage } from "./catalog-utils.js";

const decoder = new TextDecoder();
const assets = new Map();
let profiles;
let cachedSearch;
let latestRequest = 0;

function* protobuf(bytes, wide = false) {
    let position = 0;
    function readInteger() {
        let value = 0;
        let multiplier = 1;
        while (position < bytes.length && multiplier <= 2 ** 49) {
            const byte = bytes[position++];
            value += (byte & 127) * multiplier;
            if (byte < 128) return value;
            multiplier *= 128;
        }
        throw new Error("Invalid protobuf integer");
    }
    function readWideInteger() {
        let value = 0n;
        for (let shift = 0n; position < bytes.length && shift < 70n; shift += 7n) {
            const byte = bytes[position++];
            value |= BigInt(byte & 127) << shift;
            if (byte < 128) return value;
        }
        throw new Error("Invalid protobuf attribute");
    }
    while (position < bytes.length) {
        const key = readInteger();
        const field = key >>> 3;
        switch (key & 7) {
            case 0:
                yield [field, wide ? readWideInteger() : readInteger()];
                break;
            case 2: {
                const length = readInteger();
                const end = position + length;
                if (!Number.isSafeInteger(end) || end > bytes.length) throw new Error("Truncated protobuf field");
                yield [field, bytes.subarray(position, end)];
                position = end;
                break;
            }
            default:
                throw new Error("Unsupported protobuf field");
        }
    }
}

async function indexAsset(url, profile) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 75_000);
    try {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const bytes = new Uint8Array(await response.arrayBuffer());
        const checksum = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        const hash = Array.from(checksum, byte => byte.toString(16).padStart(2, "0")).join("");
        if (bytes.byteLength !== profile.bytes || hash !== profile.sha256) throw new Error("Checksum mismatch");

        const groups = new Map();
        for (const [field, group] of protobuf(bytes)) {
            const first = protobuf(group).next().value;
            if (field !== 1 || first?.[0] !== 1) throw new Error("Invalid group");
            const tag = decoder.decode(first[1]).toUpperCase();
            if (groups.has(tag)) throw new Error("Duplicate group");
            groups.set(tag, group);
        }
        return groups;
    } finally {
        clearTimeout(timeout);
    }
}

function attribute(bytes) {
    const fields = new Map(protobuf(bytes, true));
    const name = decoder.decode(fields.get(1));
    if (fields.has(2)) return fields.get(2) ? name : `${name}=false`;
    if (fields.has(3)) return `${name}=${BigInt.asIntN(64, fields.get(3))}`;
    return name;
}

const domainTypes = ["pattern", "pattern", "wildcard", "domain"];

function domainRow(bytes, includeAttributes = false) {
    const row = { type: "pattern", domainType: 0, value: "", attributes: [] };
    for (const [field, data] of protobuf(bytes)) {
        if (field === 1) {
            row.domainType = data;
            row.type = domainTypes[data];
        }
        if (field === 2) row.value = decoder.decode(data);
        if (field === 3 && includeAttributes) row.attributes.push(attribute(data));
    }
    return row;
}

function prefixParts(bytes) {
    let ip;
    let prefix = 0;
    for (const [field, value] of protobuf(bytes)) {
        if (field === 1) ip = value;
        if (field === 2) prefix = value;
    }
    const type = ip.length === 4 ? "ipv4_cidr" : "ipv6_cidr";
    return { ip, type, prefix };
}

function prefixValue({ ip, prefix }) {
    if (ip.length === 4) return `${ip.join(".")}/${prefix}`;
    const segments = [];
    for (let index = 0; index < ip.length; index += 2) {
        segments.push(((ip[index] << 8) | ip[index + 1]).toString(16));
    }
    const host = new URL(`http://[${segments.join(":")}]/`).hostname.slice(1, -1);
    return `${host}/${prefix}`;
}

function containsAddress({ ip, prefix }, address) {
    if (ip.length !== address.octets.length) return false;
    const bytes = prefix >> 3;
    for (let index = 0; index < bytes; index += 1) {
        if (ip[index] !== address.octets[index]) return false;
    }
    const tail = prefix & 7;
    return !tail || (ip[bytes] >> (8 - tail)) === (address.octets[bytes] >> (8 - tail));
}

function matchesRule(bytes, kind, filters) {
    const { terms, wildcards, type } = filters;
    if (kind === "site") {
        const rule = domainRow(bytes);
        if (type !== "site" && type && rule.type !== type) return false;
        const value = rule.value.toLowerCase();
        return (wildcards || rule.type !== "wildcard") && terms.every(term =>
            value.includes(term.text) || (rule.type === "wildcard" && term.hostname?.endsWith(`.${value}`)));
    }
    const rule = prefixParts(bytes);
    if (type !== "ip" && type && rule.type !== type) return false;
    let value;
    return terms.every(term => {
        if (term.address) return containsAddress(rule, term.address);
        value ??= prefixValue(rule);
        return value.includes(term.text);
    });
}

function selectedProfiles({ type, terms }) {
    const hasAddress = terms.some(term => term.address);
    const canMatchIP = terms.every(term => /^[a-f0-9:./]+$/.test(term.text));
    return profiles.filter(({ kind }) => kind === "site"
        ? !hasAddress && (!type || ["site", "domain", "wildcard", "pattern"].includes(type))
        : canMatchIP && (!type || ["ip", "ipv4_cidr", "ipv6_cidr"].includes(type)));
}

function getAsset(profile) {
    if (!assets.has(profile.url)) {
        assets.set(profile.url, indexAsset(profile.url, profile).catch(error => {
            assets.delete(profile.url);
            throw error;
        }));
    }
    return assets.get(profile.url);
}

function sortedGroups(profile, tag) {
    if (tag) return Object.hasOwn(profile.groups, tag) ? [tag] : [];
    const keys = Object.keys(profile.groups);
    const preferred = ["IR", "CATEGORY-IR"].filter(key => Object.hasOwn(profile.groups, key));
    return [...preferred, ...keys.filter(key => !preferred.includes(key))];
}

async function searchGroups(filters, request) {
    const key = JSON.stringify(filters, (name, value) => typeof value === "bigint" ? value.toString() : value);
    if (cachedSearch?.key === key) return cachedSearch;
    for (const { address } of filters.terms) {
        if (address) {
            address.octets = Uint8Array.from({ length: address.bits / 8 }, (_, index) =>
                Number((address.number >> BigInt(address.bits - 8 * (index + 1))) & 255n));
        }
    }
    const groups = [];
    let total = 0;
    for (const profile of selectedProfiles(filters)) {
        const tags = sortedGroups(profile, filters.group);
        const unfiltered = !filters.terms.length && (!filters.type || filters.type === profile.kind)
            && (filters.wildcards || profile.kind === "ip");
        const index = unfiltered || !tags.length ? null : await getAsset(profile);
        if (request !== latestRequest) return null;
        for (const tag of tags) {
            let count = profile.groups[tag];
            let indices;
            if (index) {
                const group = index.get(tag);
                if (!group) throw new Error("Missing group");
                indices = [];
                let ordinal = 0;
                for (const [field, member] of protobuf(group)) {
                    if (field !== 2) continue;
                    if (matchesRule(member, profile.kind, filters)) indices.push(ordinal);
                    ordinal += 1;
                }
                count = indices.length;
            }
            if (count) groups.push({ profile, tag, indices, count });
            total += count;
        }
    }
    cachedSearch = { key, groups, total };
    return cachedSearch;
}

async function groupSlice(segment, offset, limit) {
    const { profile, tag, indices } = segment;
    const group = (await getAsset(profile)).get(tag);
    if (!group) throw new Error("Missing group");
    const rows = [];
    let ordinal = 0;
    let inverse = false;
    for (const [field, member] of protobuf(group)) {
        if (field === 3 && profile.kind === "ip") inverse = member !== 0;
        if (field !== 2) continue;
        const selected = indices ? indices[offset + rows.length] : offset + rows.length;
        if (rows.length < limit && ordinal === selected) {
            const rule = profile.kind === "site" ? domainRow(member, true) : prefixParts(member);
            rows.push({
                tag, type: rule.type, domainType: rule.domainType, attributes: rule.attributes,
                value: rule.value ?? prefixValue(rule),
            });
        }
        ordinal += 1;
    }
    if (rows.length !== limit) throw new Error("Group count mismatch");
    return rows.map(rule => ({ ...rule, inverse }));
}

async function loadPage(groups, offset, limit) {
    const slices = [];
    for (const group of groups) {
        if (offset >= group.count) {
            offset -= group.count;
            continue;
        }
        const take = Math.min(group.count - offset, limit);
        slices.push(groupSlice(group, offset, take));
        limit -= take;
        if (!limit) break;
        offset = 0;
    }
    return (await Promise.all(slices)).flat();
}

self.addEventListener("message", async ({ data }) => {
    if (data.profiles) {
        profiles = data.profiles;
        return;
    }
    const { id, filters, localCount, page, size } = data;
    latestRequest = id;
    try {
        const matches = await searchGroups(filters, id);
        if (!matches || id !== latestRequest) return;
        const window = catalogPage(localCount, matches.total, page, size);
        const wanted = window.order.filter(item => !item.local);
        const rows = wanted.length ? await loadPage(matches.groups, wanted[0].index, wanted.length) : [];
        if (id === latestRequest) self.postMessage({ id, total: matches.total, rows });
    } catch {
        if (id === latestRequest) self.postMessage({ id, error: true });
    }
});
