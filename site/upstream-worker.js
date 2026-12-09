import { catalogPage, parseAddress } from "./catalog-utils.js";

const shardCache = new Map();
const filterTypes = { domain_suffix: "wildcard", domain_regex: "pattern", domain_keyword: "pattern" };
let shards;
let cachedSearch;
let latestRequest = 0;

function loadShard(shard) {
    let loaded = shardCache.get(shard.url);
    shardCache.delete(shard.url);
    if (!loaded) {
        loaded = fetch(shard.url).then(async response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const rows = await response.json();
            if (rows.length !== shard.count) throw new Error("Catalog shard count mismatch");
            return rows;
        }).catch(error => {
            shardCache.delete(shard.url);
            throw error;
        });
    }
    shardCache.set(shard.url, loaded);
    if (shardCache.size > 8) shardCache.delete(shardCache.keys().next().value);
    return loaded;
}

function selectedShards({ type, terms, group }) {
    return shards.filter(shard => {
        if (group && !shard.groups.includes(group)) return false;
        if (shard.kind === "site") {
            return (!type || ["site", "domain", "wildcard", "pattern"].includes(type))
                && !terms.some(term => term.address);
        }
        if (type && type !== "ip" && ![shard.kind, shard.kind + "_cidr"].includes(type)) return false;
        const bits = shard.kind === "ipv4" ? 32 : 128;
        return terms.every(term => term.address ? term.address.bits === bits : /^[a-f0-9:./]+$/.test(term.text));
    });
}

function containsAddress(value, target) {
    const slash = value.indexOf("/");
    const address = slash < 0 ? value : value.slice(0, slash);
    const shift = slash < 0 ? 0n : BigInt(target.bits - Number(value.slice(slash + 1)));
    const network = parseAddress(address);
    return (network.number >> shift) === (target.number >> shift);
}

function matchesRule([kind, value, groups], { type, group, terms, wildcards }, family) {
    if (group && !groups.includes(group)) return false;
    const isSite = family === "site";
    const wildcard = kind === "domain_suffix";
    const filterType = filterTypes[kind] ?? kind;
    if (!wildcards && wildcard) return false;
    if (type && type !== filterType && type !== (isSite ? "site" : "ip")) return false;
    const text = value.toLowerCase();
    const prefix = kind === "ipv4" ? 32 : kind === "ipv6" ? 128 : null;
    return terms.every(term => term.address ? containsAddress(value, term.address)
        : text.includes(term.text) || (wildcard && term.hostname?.endsWith(`.${text}`))
            || (prefix && term.text === `${text}/${prefix}`));
}

async function matchingShard(shard, filters) {
    const unfiltered = !filters.group && !filters.terms.length && (shard.kind === "site"
        ? filters.wildcards && (!filters.type || filters.type === "site")
        : !filters.type || filters.type === "ip");
    if (unfiltered) return { shard, count: shard.count, indices: null };

    const rows = await loadShard(shard);
    const indices = [];
    for (const [index, row] of rows.entries()) {
        if (matchesRule(row, filters, shard.kind)) indices.push(index);
    }
    return { shard, count: indices.length, indices };
}

async function searchShards(filters, request) {
    const key = JSON.stringify(filters, (name, value) => typeof value === "bigint" ? value.toString() : value);
    if (cachedSearch?.key === key) return cachedSearch;
    const selected = selectedShards(filters);
    const matches = [];
    for (let start = 0; start < selected.length; start += 4) {
        const batch = await Promise.all(selected.slice(start, start + 4).map(shard => matchingShard(shard, filters)));
        if (request !== latestRequest) return null;
        matches.push(...batch.filter(item => item.count));
    }
    cachedSearch = { key, matches, total: matches.reduce((sum, item) => sum + item.count, 0) };
    return cachedSearch;
}

async function loadPage(matches, offset, limit) {
    const slices = [];
    for (const { shard, count, indices } of matches) {
        if (offset >= count) {
            offset -= count;
            continue;
        }
        const start = offset;
        const take = Math.min(count - offset, limit);
        slices.push(loadShard(shard).then(rows => indices
            ? indices.slice(start, start + take).map(index => rows[index])
            : rows.slice(start, start + take)));
        limit -= take;
        if (!limit) break;
        offset = 0;
    }
    return (await Promise.all(slices)).flat();
}

self.addEventListener("message", async ({ data }) => {
    if (data.shards) {
        shards = data.shards;
        return;
    }
    const { id, filters, localCount, page, size } = data;
    latestRequest = id;
    try {
        const results = await searchShards(filters, id);
        if (!results || id !== latestRequest) return;
        const window = catalogPage(localCount, results.total, page, size);
        const wanted = window.order.filter(item => !item.local);
        const rows = wanted.length ? await loadPage(results.matches, wanted[0].index, wanted.length) : [];
        if (id === latestRequest) self.postMessage({ id, total: results.total, rows });
    } catch {
        if (id === latestRequest) self.postMessage({ id, error: true });
    }
});
