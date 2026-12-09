import { normalized, parseAddress } from "./catalog-utils.js";

const decoder = new TextDecoder();
const assets = new Map();
let activeGroup;

function* protobuf(bytes) {
    let position = 0;
    function readInteger() {
        let value = 0n;
        for (let shift = 0n; position < bytes.length && shift < 70n; shift += 7n) {
            const byte = bytes[position++];
            value |= BigInt(byte & 127) << shift;
            if (byte < 128) return value;
        }
        throw new Error("Invalid protobuf integer");
    }
    while (position < bytes.length) {
        const key = Number(readInteger());
        const field = key >>> 3;
        switch (key & 7) {
            case 0:
                yield [field, readInteger()];
                break;
            case 2: {
                const length = Number(readInteger());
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
    const fields = new Map(protobuf(bytes));
    const name = decoder.decode(fields.get(1));
    if (fields.has(2)) return fields.get(2) ? name : `${name}=false`;
    if (fields.has(3)) return `${name}=${BigInt.asIntN(64, fields.get(3))}`;
    return name;
}

function domainRow(bytes) {
    const row = { kind: 0, value: "", attributes: [] };
    for (const [field, data] of protobuf(bytes)) {
        if (field === 1) row.kind = Number(data);
        if (field === 2) row.value = decoder.decode(data);
        if (field === 3) row.attributes.push(attribute(data));
    }
    return row;
}

function prefixRow(bytes) {
    const fields = new Map(protobuf(bytes));
    const ip = fields.get(1);
    const bits = ip.length * 8;
    const prefix = Number(fields.get(2) ?? 0n);
    let hostname;
    if (bits === 32) {
        hostname = ip.join(".");
    } else {
        const segments = [];
        for (let index = 0; index < ip.length; index += 2) {
            segments.push(((ip[index] << 8) | ip[index + 1]).toString(16));
        }
        hostname = new URL(`http://[${segments.join(":")}]/`).hostname.slice(1, -1);
    }
    const shift = BigInt(bits - prefix);
    const number = ip.reduce((value, byte) => (value << 8n) | BigInt(byte), 0n);
    return { kind: bits === 32 ? "ipv4" : "ipv6", value: `${hostname}/${prefix}`, bits, shift, network: number >> shift };
}

function readRows(group, type, expectedCount) {
    const rows = [];
    const decode = type === "ip" ? prefixRow : domainRow;
    let inverse = false;
    for (const [field, data] of protobuf(group)) {
        if (field === 2) rows.push(decode(data));
        if (type === "ip" && field === 3) inverse = data !== 0n;
    }
    if (rows.length !== expectedCount) throw new Error("Group count mismatch");
    return { rows, inverse };
}

self.addEventListener("message", async ({ data }) => {
    const { id, url, profile, tag, expectedCount, type, q, page, size } = data;
    try {
        if (!assets.has(url)) {
            assets.set(url, indexAsset(url, profile).catch(error => {
                assets.delete(url);
                throw error;
            }));
        }
        const index = await assets.get(url);
        if (activeGroup?.url !== url || activeGroup.tag !== tag) {
            const group = index.get(tag);
            if (!group) throw new Error("Group missing");
            activeGroup = { url, tag, group: readRows(group, type, expectedCount) };
        }
        const { rows, inverse } = activeGroup.group;
        const text = normalized(q);
        const address = type === "ip" ? parseAddress(text) : null;
        const matches = !text ? rows : rows.filter(row => {
            if (address) return row.bits === address.bits && (address.number >> row.shift) === row.network;
            const value = row.value.toLowerCase();
            return value.includes(text) || (row.kind === 2 && text.endsWith(`.${value}`));
        });
        const pages = Math.max(1, Math.ceil(matches.length / size));
        const current = Math.min(page, pages);
        const items = matches.slice((current - 1) * size, current * size).map(({ value, kind, attributes }) => ({ value, kind, attributes }));
        self.postMessage({ id, page: current, pages, total: matches.length, items, inverse });
    } catch {
        self.postMessage({ id, error: true });
    }
});
