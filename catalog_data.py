"""Generate the downloadable catalog from the curated rules and pinned routing assets."""

import hashlib
from ipaddress import ip_address
import json

from v2ray_data import TAG, domain_value, fields, prefix_address, unique_asset, verified_assets


DOMAIN_TYPES = {
    0: ("domain_keyword", "keyword"),
    1: ("domain_regex", "regex"),
    2: ("domain_suffix", "suffix_including_apex"),
    3: ("domain", "exact"),
}
TEXT_FILES = (
    "all.txt", "domains.txt", "wildcards.txt", "ipv4.txt", "ipv6.txt",
    "ipv4-cidrs.txt", "ipv6-cidrs.txt", "ip-ranges.txt",
)


def attribute_data(raw):
    values = dict(fields(raw))
    attribute = {"key": bytes(values[1]).decode("utf-8")}
    if 2 in values:
        attribute["bool"] = bool(values[2])
    if 3 in values:
        number = values[3]
        attribute["int"] = number - (1 << 64) if number >= (1 << 63) else number
    return attribute


def upstream_entries(filename, contents):
    def priority(group):
        tag = bytes(next(fields(group))[1]).decode("ascii").upper()
        return tag not in {"IR", "CATEGORY-IR"}

    for group in sorted((group for _, group in fields(memoryview(contents))), key=priority):
        metadata = dict((field, value) for field, value in fields(group) if field != 2)
        tag = bytes(metadata[1]).decode("ascii").upper()
        for field, member in fields(group):
            if field != 2:
                continue
            if filename == "geosite.dat":
                values = list(fields(member))
                values_by_field = dict(values)
                domain_type = values_by_field.get(1, 0)
                kind, _ = DOMAIN_TYPES[domain_type]
                value = domain_value(domain_type, bytes(values_by_field[2]).decode("utf-8"))
                entry = {"type": kind, "value": value, "group": tag}
                attributes = [attribute_data(raw) for key, raw in values if key == 3]
                if attributes:
                    entry["attributes"] = attributes
            else:
                values = dict(fields(member))
                prefix = values.get(2, 0)
                address = ip_address(prefix_address(values[1], prefix))
                kind = f"ipv{address.version}"
                value = str(address)
                if prefix != address.max_prefixlen:
                    kind += "_cidr"
                    value += f"/{prefix}"
                entry = {"type": kind, "value": value, "group": tag}
                if metadata.get(3):
                    entry["inverse"] = True
            yield entry


def add_text_rule(text_lists, entry):
    kind, value = entry["type"], entry["value"]
    if "\n" in value or "\r" in value:
        raise ValueError("a text rule must fit on a single line")
    if kind in {"domain_keyword", "domain_regex"}:
        prefix = "keyword" if kind == "domain_keyword" else "regexp"
        text_lists["all.txt"].add(f"{prefix}:{value}")
        return
    if kind in {"domain", "domain_suffix"}:
        text_lists["domains.txt"].add(value)
    if kind in {"wildcard", "domain_suffix"}:
        wildcard = f"*.{value}" if kind == "domain_suffix" else value
        text_lists["wildcards.txt"].add(wildcard)
        text_lists["all.txt"].add(wildcard)
    if kind in {"ipv4", "ipv6"}:
        text_lists[f"{kind}.txt"].add(value)
        prefix = 32 if kind == "ipv4" else 128
        cidr = f"{value}/{prefix}"
        text_lists[f"{kind}-cidrs.txt"].add(cidr)
        text_lists["ip-ranges.txt"].add(cidr)
    if kind in {"ipv4_cidr", "ipv6_cidr"}:
        family = kind.split("_", 1)[0]
        text_lists[f"{family}-cidrs.txt"].add(value)
        text_lists["ip-ranges.txt"].add(value)
        address, prefix = value.rsplit("/", 1)
        if prefix == ("32" if family == "ipv4" else "128"):
            text_lists[f"{family}.txt"].add(address)
    text_lists["all.txt"].add(value)


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def rule_identity(entry):
    kind, value = entry["type"], entry["value"]
    if kind.endswith("_cidr"):
        family = kind.removesuffix("_cidr")
        host, prefix = value.rsplit("/", 1)
        if prefix == ("32" if family == "ipv4" else "128"):
            kind, value = family, host
    return kind, value, entry.get("inverse", False)


def record_membership(groups, tag, attributes):
    if not attributes and groups.get(tag) is None:
        groups.setdefault(tag, None)
        return
    variants = groups.get(tag)
    if variants is None:
        variants = [[]] if tag in groups else []
        groups[tag] = variants
    attributes = sorted(
        {compact_json(attribute): attribute for attribute in attributes}.values(),
        key=lambda item: (item["key"], compact_json(item)),
    )
    if attributes not in variants:
        variants.append(attributes)


def catalog_entries(curated, memberships):
    for (kind, value, inverse), groups in memberships.items():
        key = kind, value, inverse
        entry = {**curated.get(key, {"type": kind, "value": value}), "groups": sorted(groups)}
        if inverse:
            entry["inverse"] = True
        attributes = {tag: variants for tag, variants in groups.items() if variants}
        if attributes:
            entry["group_attributes"] = attributes
        yield key in curated, entry


def save_index_file(directory, name, data):
    contents = compact_json(data).encode("utf-8")
    digest = hashlib.sha256(contents).hexdigest()[:16]
    filename = f"{name}-{digest}.json"
    (directory / filename).write_bytes(contents)
    return filename


def save_search_shard(directory, kind, rows, shards):
    filename = save_index_file(directory, kind, rows)
    tags = sorted({tag for _, _, groups, *_ in rows for tag in groups})
    shards.append({"url": filename, "kind": kind, "count": len(rows), "groups": tags})
    rows.clear()


def build_catalog(dataset, local_dir, output, source_dir=None):
    manifest = json.loads((local_dir / "upstream.json").read_text(encoding="utf-8"))
    snapshot = list(verified_assets(local_dir, source_dir))
    text_lists = {name: set() for name in TEXT_FILES}
    counts = dataset["catalog"]
    sources = {
        "curated": {
            **counts["sources"]["curated"],
            "group": TAG,
            "license": "https://creativecommons.org/licenses/by/4.0/",
        },
        "chocolate4u": {**counts["sources"]["chocolate4u"], **manifest["source"]},
    }
    curated = {rule_identity(entry): entry for entry in dataset["entries"]}
    memberships = {key: {TAG: None} for key in curated}
    tags = set()
    files = ["iran.json", *TEXT_FILES]
    for filename, upstream, local in snapshot:
        name = f"v2ray/{filename}"
        (output / name).write_bytes(unique_asset(filename, upstream + local))
        files.append(name)
        number = 0
        for number, entry in enumerate(upstream_entries(filename, upstream), start=1):
            tag = entry["group"]
            tags.add(tag)
            record_membership(memberships.setdefault(rule_identity(entry), {}), tag, entry.get("attributes", []))
        if number != counts["sources"]["chocolate4u"]["rule_counts"][filename]:
            raise ValueError(f"upstream rule count differs for {filename}")
    total = len(memberships)
    header = {
        "schema_version": 3,
        "name": dataset["name"],
        "catalog": {
            "total_rules": total,
            "source_rule_count": counts["source_rule_count"],
            "duplicates_removed": counts["source_rule_count"] - total,
            "sources": sources,
            "upstream_matches": {
                **dict(DOMAIN_TYPES.values()), "ipv4": "exact", "ipv6": "exact",
                "ipv4_cidr": "cidr", "ipv6_cidr": "cidr",
            },
        },
    }
    directory = output / "catalog"
    directory.mkdir(exist_ok=True)
    pending = {"site": [], "ipv4": [], "ipv6": []}
    shards = []
    shared = {}
    with (output / "iran.json").open("w", encoding="utf-8", newline="\n") as document:
        document.write(compact_json(header)[:-1] + ',"entries":[')
        for index, (is_curated, entry) in enumerate(catalog_entries(curated, memberships)):
            document.write(",\n" if index else "\n")
            document.write(compact_json(entry))
            add_text_rule(text_lists, entry)
            kind, value, groups = entry["type"], entry["value"], entry["groups"]
            if is_curated:
                if len(groups) > 1:
                    shared[f"{kind}:{value}"] = {
                        "groups": [tag for tag in groups if tag != TAG],
                        "attributes": entry.get("group_attributes"),
                    }
                continue
            family = kind.split("_", 1)[0] if kind.startswith("ip") else "site"
            row = [kind, value, groups]
            if entry.get("inverse") or entry.get("group_attributes"):
                row.extend((entry.get("inverse", False), entry.get("group_attributes")))
            rows = pending[family]
            rows.append(row)
            if len(rows) >= 50_000:
                save_search_shard(directory, family, rows, shards)
        document.write("\n]}\n")
    for family, rows in pending.items():
        if rows:
            save_search_shard(directory, family, rows, shards)
    shards.sort(key=lambda shard: shard["kind"] != "site")
    index_name = save_index_file(directory, "index", {"groups": sorted(tags), "shared": shared, "shards": shards})
    files.extend(f"catalog/{shard['url']}" for shard in shards)
    files.append(f"catalog/{index_name}")

    for name, items in text_lists.items():
        if name == "all.txt":
            # A singleton CIDR and the corresponding address have the same scope.
            items.difference_update(f"{value}/32" for value in text_lists["ipv4.txt"])
            items.difference_update(f"{value}/128" for value in text_lists["ipv6.txt"])
            items.update(text_lists["ipv4.txt"], text_lists["ipv6.txt"])
        with (output / name).open("w", encoding="utf-8", newline="\n") as stream:
            stream.writelines(value + "\n" for value in sorted(items))
    checksums_path = output / "SHA256SUMS"
    checksums = {
        name: digest for digest, name in
        (line.split("  ", 1) for line in checksums_path.read_text(encoding="ascii").splitlines())
    }
    for name in files:
        with (output / name).open("rb") as stream:
            checksums[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    checksums_path.write_text(
        "".join(f"{digest}  {name}\n" for name, digest in sorted(checksums.items())),
        encoding="ascii", newline="\n",
    )
    domain_count = sum(shard["count"] for shard in shards if shard["kind"] == "site")
    print(f"Exported {total:,} unique rules and removed {counts['source_rule_count'] - total:,} duplicates.")
    return f"catalog/{index_name}", (domain_count, total - len(curated) - domain_count)
