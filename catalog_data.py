"""Generate the downloadable catalog from the curated rules and pinned routing assets."""

import hashlib
from ipaddress import ip_address
import json

from v2ray_data import TAG, fields, verified_assets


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
    for _, group in fields(memoryview(contents)):
        metadata = dict((field, value) for field, value in fields(group) if field != 2)
        tag = bytes(metadata[1]).decode("ascii").upper()
        for field, member in fields(group):
            if field != 2:
                continue
            if filename == "geosite.dat":
                values = list(fields(member))
                values_by_field = dict(values)
                kind, _ = DOMAIN_TYPES[values_by_field.get(1, 0)]
                value = bytes(values_by_field[2]).decode("utf-8")
                entry = {"type": kind, "value": value, "group": tag}
                attributes = [attribute_data(raw) for key, raw in values if key == 3]
                if attributes:
                    entry["attributes"] = attributes
            else:
                values = dict(fields(member))
                address = ip_address(bytes(values[1]))
                prefix = values.get(2, 0)
                entry = {
                    "type": f"ipv{address.version}_cidr", "value": f"{address}/{prefix}",
                    "group": tag,
                }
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
    if kind in {"ipv4_cidr", "ipv6_cidr"}:
        network, prefix = value.rsplit("/", 1)
        family = kind.split("_", 1)[0]
        text_lists[f"{family}-cidrs.txt"].add(value)
        text_lists["ip-ranges.txt"].add(value)
        if prefix == ("32" if family == "ipv4" else "128"):
            text_lists[f"{family}.txt"].add(network)
    text_lists["all.txt"].add(value)


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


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
    header = {
        "schema_version": 2,
        "name": dataset["name"],
        "catalog": {
            "total_rules": counts["total_rules"],
            "sources": sources,
            "upstream_matches": {**dict(DOMAIN_TYPES.values()), "ipv4_cidr": "cidr", "ipv6_cidr": "cidr"},
        },
    }
    files = ["iran.json", *TEXT_FILES]
    count = 0
    def entries():
        for entry in dataset["entries"]:
            yield {**entry, "group": TAG}
        for filename, upstream, local in snapshot:
            name = f"v2ray/{filename}"
            with (output / name).open("wb") as stream:
                stream.write(upstream)
                stream.write(local)
            files.append(name)
            number = 0
            for number, entry in enumerate(upstream_entries(filename, upstream), start=1):
                yield entry
            if number != counts["sources"]["chocolate4u"]["rule_counts"][filename]:
                raise ValueError(f"merged rule count differs for {filename}")

    with (output / "iran.json").open("w", encoding="utf-8", newline="\n") as document:
        document.write(compact_json(header)[:-1] + ',"entries":[')
        for entry in entries():
            document.write(",\n" if count else "\n")
            document.write(compact_json(entry))
            add_text_rule(text_lists, entry)
            count += 1
        document.write("\n]}\n")
    if count != counts["total_rules"]:
        raise ValueError("merged catalog rule count differs")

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
    print(f"Exported {count:,} combined catalog rules.")
