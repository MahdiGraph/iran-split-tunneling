#!/usr/bin/env python3
"""Validate the canonical dataset and build the offline distribution files."""

import argparse
from collections import Counter
from datetime import date
from functools import cache
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import unicodedata
from urllib.parse import urlsplit

from v2ray_data import FILES, UPSTREAM_TAG, group_sizes, routing_assets

ROOT = Path(__file__).resolve().parent
SCHEMA_VERSION = 1
TYPES_TO_MATCH = {
    "domain": "exact",
    "wildcard": "subdomains",
    "ipv4": "exact",
    "ipv4_cidr": "cidr",
    "ipv6": "exact",
    "ipv6_cidr": "cidr",
}
TEXT_LISTS = {
    "all.txt": set(TYPES_TO_MATCH),
    "domains.txt": {"domain"},
    "wildcards.txt": {"wildcard"},
    "ipv4.txt": {"ipv4"},
    "ipv4-cidrs.txt": {"ipv4_cidr"},
    "ipv6.txt": {"ipv6"},
    "ipv6-cidrs.txt": {"ipv6_cidr"},
    "ip-ranges.txt": {"ipv4_cidr", "ipv6_cidr"},
}
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
PRIVATE_SUFFIXES = {"alt", "arpa", "corp", "home", "internal", "invalid", "lan", "local", "localhost", "onion", "test"}
EXAMPLE_DOMAINS = {"example", "example.com", "example.net", "example.org"}
MIN_PREFIX = {4: 16, 6: 32}
IPV6_UNICAST = ipaddress.ip_network("2000::/3")

# The IANA special-purpose blocks, including anycast protocol assignments, are
# outside the dataset's scope. Explicit ranges keep validation stable across
# Python versions. IPv6 entries must also be inside global unicast space.
SPECIAL_NETWORKS = {
    4: tuple(map(ipaddress.ip_network, (
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
        "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24",
        "192.31.196.0/24", "192.52.193.0/24", "192.88.99.0/24", "192.168.0.0/16",
        "192.175.48.0/24", "198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24",
        "224.0.0.0/4", "240.0.0.0/4",
    ))),
    6: tuple(map(ipaddress.ip_network, (
        "2001::/23", "2001:db8::/32", "2002::/16", "2620:4f:8000::/48", "3fff::/20",
    ))),
}


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_keys,
        parse_constant=reject_constant,
    )


def normalize_domain(value):
    """Return a hostname in a conservative, lossless IDNA subset."""
    value = unicodedata.normalize("NFC", value.removesuffix(".").lower())
    labels = []
    for label in value.split("."):
        ascii_label = label.encode("idna").decode("ascii")
        if not LABEL.fullmatch(ascii_label):
            raise ValueError("invalid DNS label")
        if ascii_label.startswith("xn--"):
            decoded = ascii_label.encode("ascii").decode("idna")
            if decoded == ascii_label or decoded.encode("idna").decode("ascii") != ascii_label:
                raise ValueError("invalid Punycode label")
        else:
            decoded = ascii_label
        if not label.isascii() and decoded != label:
            raise ValueError("Unicode hostname would change under IDNA normalization")
        labels.append(ascii_label)

    domain = ".".join(labels)
    if len(labels) < 2 or len(domain) > 253 or not labels[-1][0].isalpha():
        raise ValueError("expected a valid fully qualified hostname")
    if labels[-1] in PRIVATE_SUFFIXES:
        raise ValueError("special-use or internal DNS suffix")
    return domain


def parent_domains(domain):
    """Yield the successive parents of a DNS name, excluding the name itself."""
    while "." in domain:
        _, domain = domain.split(".", 1)
        yield domain


@cache
def public_suffix_rules():
    rules = (ROOT / "vendor/publicsuffix/public_suffix_list.dat").read_text(encoding="utf-8")
    exact, wildcard, exceptions = set(), set(), set()
    for line in rules.splitlines():
        if not line or line.startswith("//"):
            continue
        # Encode upstream Unicode rules for comparison with normalized hostnames.
        if line.startswith("!"):
            exceptions.add(line[1:].encode("idna").decode("ascii"))
        elif line.startswith("*."):
            wildcard.add(line[2:].encode("idna").decode("ascii"))
        else:
            exact.add(line.encode("idna").decode("ascii"))
    return exact, wildcard, exceptions


def is_public_suffix(domain):
    exact, wildcard, exceptions = public_suffix_rules()
    if exceptions.intersection((domain, *parent_domains(domain))):
        return False
    parent = domain.partition(".")[2]
    return not parent or domain in exact or parent in wildcard


def parse_ip(value, entry_type):
    expected_version = 4 if entry_type.startswith("ipv4") else 6
    is_range = entry_type.endswith("_cidr")
    if "%" in value:
        raise ValueError("IP zone identifiers are not supported")
    if is_range:
        if not re.search(r"/(?:0|[1-9][0-9]{0,2})\Z", value):
            raise ValueError("CIDRs require a decimal prefix length")
        network = ipaddress.ip_network(value, strict=True)
        normalized = str(network)
    else:
        address = ipaddress.ip_address(value)
        network = ipaddress.ip_network(address)
        normalized = str(address)

    if network.version != expected_version:
        raise ValueError(f"expected IPv{expected_version}")
    if network.prefixlen < MIN_PREFIX[network.version]:
        raise ValueError("CIDR is too broad")
    if network.version == 6 and not network.subnet_of(IPV6_UNICAST):
        raise ValueError("IPv6 destination must be in global unicast space")
    if any(network.overlaps(block) for block in SPECIAL_NETWORKS[network.version]):
        raise ValueError("IP rule overlaps non-public or special-use address space")
    return normalized, network


def clean_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    if any(unicodedata.category(char) in {"Cc", "Cs"} for char in value):
        raise ValueError(f"{field} contains control characters")
    return unicodedata.normalize("NFC", value.strip())


def validate_reference(value):
    value = clean_text(value, "reference")
    if any(char.isspace() or char == "\\" for char in value):
        raise ValueError("invalid whitespace or backslash in reference URL")
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None:
        raise ValueError("references must be public HTTP(S) URLs without credentials")
    normalize_domain(url.hostname)
    default_port = 443 if url.scheme == "https" else 80
    if url.netloc.lower() not in {url.hostname, f"{url.hostname}:{default_port}"}:
        raise ValueError("reference URL has an invalid authority")
    return value


def validate_entry(raw, entry_schema):
    fields = entry_schema["required"]
    if not isinstance(raw, dict) or raw.keys() != set(fields):
        raise ValueError("entry fields must match the schema")
    entry = {key: raw[key] for key in fields}
    for field in ("type", "match", "category", "necessity"):
        if entry[field] not in entry_schema["properties"][field]["enum"]:
            raise ValueError(f"invalid {field}")
    entry_type = entry["type"]
    if entry["match"] != TYPES_TO_MATCH[entry_type]:
        raise ValueError(f"incorrect match for {entry_type}")

    for field in ("value", "name", "reason", "name_fa", "reason_fa"):
        if entry[field] is not None or field not in {"name_fa", "reason_fa"}:
            entry[field] = clean_text(entry[field], field)
    value = entry["value"]
    network = None
    if entry_type in {"domain", "wildcard"}:
        if entry_type == "wildcard" and not value.startswith("*."):
            raise ValueError("wildcard must start with '*.'")
        domain = normalize_domain(value.removeprefix("*.") if entry_type == "wildcard" else value)
        if EXAMPLE_DOMAINS.intersection((domain, *parent_domains(domain))):
            raise ValueError("documentation hostnames cannot be published")
        if entry_type == "wildcard":
            if is_public_suffix(domain):
                raise ValueError("wildcard spans a public or shared-platform suffix")
            domain = f"*.{domain}"
        entry["value"] = domain
    else:
        entry["value"], network = parse_ip(value, entry_type)

    if not isinstance(entry["references"], list):
        raise ValueError("references must be a list")
    references = [validate_reference(url) for url in entry["references"]]
    if len(references) != len(set(references)):
        raise ValueError("duplicate reference URL")
    if entry["necessity"] == "required" and not references:
        raise ValueError("required entries need a supporting public reference")
    entry["references"] = sorted(references)

    verified = entry["last_verified"]
    if verified is not None:
        if not isinstance(verified, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", verified):
            raise ValueError("last_verified must be null or a YYYY-MM-DD date")
        try:
            date.fromisoformat(verified)
        except ValueError as exc:
            raise ValueError("last_verified is not a valid calendar date") from exc
    return entry, network


def check_overlaps(entries, networks):
    for (entry_type, value), entry in entries.items():
        if entry_type not in {"domain", "wildcard"}:
            continue
        for parent in parent_domains(value.removeprefix("*.")):
            wildcard = entries.get(("wildcard", f"*.{parent}"))
            if wildcard and wildcard["necessity"] != entry["necessity"]:
                raise ValueError(f"conflicting necessity for overlapping rules {value!r} and {wildcard['value']!r}")

    # Sorted CIDRs can only overlap if one contains the other.
    for family in networks.values():
        active = []
        for network, entry in sorted(family, key=lambda rule: rule[0]):
            while active and not network.subnet_of(active[-1][0]):
                active.pop()
            if active:
                parent, other = active[-1]
                if network == parent or entry["necessity"] != other["necessity"]:
                    issue = "duplicate coverage" if network == parent else "conflicting necessity"
                    raise ValueError(f"{issue} for overlapping rules {entry['value']!r} and {other['value']!r}")
            active.append((network, entry))


def load_entries(path, schema):
    raw = read_json(path)
    if (
        not isinstance(raw, dict) or raw.keys() != set(schema["required"])
        or type(raw["schema_version"]) is not int or raw["schema_version"] != SCHEMA_VERSION
        or not isinstance(raw["entries"], list)
    ):
        raise ValueError(f"expected a version {SCHEMA_VERSION} dataset with an entries array")

    entries = {}
    networks = {4: [], 6: []}
    for index, item in enumerate(raw["entries"]):
        try:
            entry, network = validate_entry(item, schema["$defs"]["entry"])
            key = (entry["type"], entry["value"])
            if key in entries:
                issue = "duplicate entry" if entries[key] == entry else "conflicting metadata"
                raise ValueError(f"{issue} for {entry['value']!r}")
            entries[key] = entry
            if network is not None:
                networks[network.version].append((network, entry))
        except ValueError as exc:
            raise ValueError(f"entries[{index}]: {exc}") from exc
    check_overlaps(entries, networks)
    type_order = {kind: index for index, kind in enumerate(TYPES_TO_MATCH)}
    return sorted(
        entries.values(),
        key=lambda entry: (type_order[entry["type"]], entry["value"]),
    )


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def distribution(entries, schema, network_audit=None, v2ray_upstream=None):
    properties = schema["$defs"]["entry"]["properties"]
    stats = {"total_entries": len(entries)}
    for field in ("type", "category", "necessity"):
        counts = Counter(entry[field] for entry in entries)
        stats[f"by_{field}"] = {value: counts[value] for value in properties[field]["enum"]}
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "name": "Iran Split Tunneling",
        "country": {"code": "IR", "name": "Iran", "name_fa": "ایران"},
        "description": "Curated destination rules for routing selected public services through Iranian egress.",
        "description_fa": "فهرست گزینش‌شدهٔ مقصدها برای مسیریابی سرویس‌های عمومی منتخب از مسیر خروجی ایران.",
        "stats": stats,
        "entries": entries,
    }
    outputs = {"stats.json": json_bytes(stats)}
    v2ray_assets = routing_assets(entries)
    outputs.update(v2ray_assets)
    if v2ray_upstream is not None:
        source = v2ray_upstream["source"]
        counts = {file: v2ray_upstream["files"].get(file, {}).get("rule_count", 0) for file in FILES}
        dataset["catalog"] = {
            "source_rule_count": len(entries) + sum(counts.values()),
            "sources": {
                "curated": {"entry_count": len(entries)},
                "chocolate4u": {
                    "release": source["release"], "manifest": "v2ray/upstream.json",
                    "group": UPSTREAM_TAG, "rule_counts": counts,
                },
            },
        }
        outputs["v2ray/upstream.json"] = json_bytes({
            **v2ray_upstream,
            "local_files": {
                name.rsplit("/", 1)[1]: {
                    "bytes": len(contents),
                    "sha256": hashlib.sha256(contents).hexdigest(),
                    "groups": group_sizes(contents),
                }
                for name, contents in v2ray_assets.items()
            },
        })
    outputs["iran.json"] = json_bytes(dataset)
    if network_audit is not None:
        if not isinstance(network_audit, dict) or network_audit.get("schema_version") != 1:
            raise ValueError("expected a version 1 network audit")
        asns = network_audit.get("asns")
        if not isinstance(asns, list) or any(
            not isinstance(asn, str) or not re.fullmatch(r"AS[1-9][0-9]{0,9}", asn)
            or int(asn[2:]) > 4_294_967_295
            for asn in asns
        ):
            raise ValueError("network audit ASNs must use the AS123 format")
        if len(asns) != len(set(asns)):
            raise ValueError("network audit contains duplicate ASNs")
        outputs["asns.txt"] = "".join(f"{asn}\n" for asn in sorted(asns, key=lambda asn: int(asn[2:]))).encode("ascii")
        outputs["network-audit.json"] = json_bytes(network_audit)
    for scope in (None, *stats["by_necessity"]):
        for name, types in TEXT_LISTS.items():
            path = f"{scope}/{name}" if scope else name
            items = (
                entry["value"] for entry in entries
                if entry["type"] in types and (scope is None or entry["necessity"] == scope)
            )
            outputs[path] = "".join(f"{value}\n" for value in sorted(items)).encode("utf-8")
    outputs["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(contents).hexdigest()}  {name}\n"
        for name, contents in sorted(outputs.items())
    ).encode("ascii")
    return outputs, stats


def verify_output_tree(directory, outputs):
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("dist must be a regular directory")
    paths = {path.relative_to(directory).as_posix(): path for path in directory.rglob("*")}
    expected_dirs = {name.split("/")[0] for name in outputs if "/" in name}
    unexpected = [
        name for name, path in paths.items()
        if path.is_symlink() or (path.is_dir() and name not in expected_dirs)
        or (not path.is_dir() and (name not in outputs or not path.is_file()))
    ]
    if unexpected:
        raise ValueError(f"unexpected files in dist: {', '.join(sorted(unexpected))}")


def update_distribution(directory, outputs, check):
    verify_output_tree(directory, outputs)
    stale = []
    for name, contents in sorted(outputs.items()):
        path = directory / name
        if path.is_file() and path.read_bytes() == contents:
            continue
        if check:
            stale.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                temporary_path = Path(tmp.name)
                try:
                    tmp.write(contents)
                    tmp.flush()
                    temporary_path.chmod(0o644)
                    tmp.close()
                    temporary_path.replace(path)
                finally:
                    temporary_path.unlink(missing_ok=True)
    if stale:
        raise ValueError(f"missing or stale outputs: {', '.join(stale)}; run python3 build.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify generated bytes without writing")
    args = parser.parse_args()
    try:
        schema = read_json(ROOT / "schema/entries.schema.json")
        entries = load_entries(ROOT / "data/entries.json", schema)
        network_audit = read_json(ROOT / "data/network-audit.json")
        v2ray_upstream = read_json(ROOT / "data/v2ray-upstream.json")
        outputs, stats = distribution(entries, schema, network_audit, v2ray_upstream)
        update_distribution(ROOT / "dist", outputs, args.check)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Build error: {exc}", file=sys.stderr)
        return 1
    action = "Verified" if args.check else "Built"
    summary = ", ".join(f"{name}: {count}" for name, count in stats["by_necessity"].items())
    print(f"{action} {len(outputs)} files for {stats['total_entries']} entries ({summary}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
