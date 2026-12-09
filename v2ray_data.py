"""Build V2Ray/Xray routing assets and merge an optional upstream snapshot."""

import argparse
import hashlib
from ipaddress import ip_network
import json
from pathlib import Path
import ssl
import sys
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
TAG = "IR-SPLIT-TUNNELING"
UPSTREAM_TAG = "CATEGORY-IR"
FILES = {"geosite.dat": "ir-geosite.dat", "geoip.dat": "ir-geoip.dat"}

# V2Fly routercommon/common.proto defines these message and enum fields.
def varint(number):
    encoded = bytearray()
    while number >= 128:
        encoded.append((number & 127) | 128)
        number >>= 7
    encoded.append(number)
    return bytes(encoded)


def integer(field, value):
    return varint(field << 3) + varint(value)


def blob(field, value):
    return varint((field << 3) | 2) + varint(len(value)) + value


def encode_group(tag, members):
    return blob(1, blob(1, tag.encode("ascii")) + b"".join(blob(2, member) for member in members))


def encode_domains(entries):
    exact = {entry["value"] for entry in entries if entry["type"] == "domain"}
    wild = {entry["value"][2:] for entry in entries if entry["type"] == "wildcard"}
    # RootDomain includes the apex. It is equivalent to the pair of rules.
    rules = [(3, host) for host in exact - wild] + [(2, host) for host in exact & wild]
    rules.extend((1, r"^.+\." + host.replace(".", r"\.") + "$") for host in wild - exact)
    return [integer(1, kind) + blob(2, value.encode("ascii")) for kind, value in sorted(rules)]


def encode_networks(entries):
    networks = {ip_network(entry["value"]) for entry in entries if entry["type"].startswith("ip")}
    ordered = sorted(networks, key=lambda network: (network.version, int(network.network_address), network.prefixlen))
    return [blob(1, network.network_address.packed) + integer(2, network.prefixlen) for network in ordered]


def routing_assets(entries):
    output = {}
    for filename, encode in ((FILES["geosite.dat"], encode_domains), (FILES["geoip.dat"], encode_networks)):
        groups = []
        for necessity in (None, "required", "recommended", "unknown"):
            subset = [entry for entry in entries if necessity is None or entry["necessity"] == necessity]
            members = encode(subset)
            if members:
                tag = TAG if necessity is None else f"{TAG}-{necessity.upper()}"
                groups.append(encode_group(tag, members))
        output[f"v2ray/{filename}"] = b"".join(groups)
    return output


def read_varint(data, offset):
    value = 0
    for shift in range(0, 70, 7):
        if offset >= len(data):
            break
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
    raise ValueError("invalid protobuf varint")


def fields(data):
    """Read the fields used by GeoSiteList and GeoIPList without changing them."""
    offset = 0
    while offset < len(data):
        key, offset = read_varint(data, offset)
        wire = key & 7
        if wire == 0:
            value, offset = read_varint(data, offset)
        elif wire == 2:
            size, offset = read_varint(data, offset)
            end = offset + size
            if end > len(data):
                raise ValueError("truncated protobuf field")
            value, offset = data[offset:end], end
        else:
            raise ValueError(f"unsupported protobuf wire type {wire}")
        yield key >> 3, value


def group_sizes(data):
    sizes = {}
    for field, message in fields(memoryview(data)):
        if field != 1 or not isinstance(message, memoryview):
            raise ValueError("expected a GeoSiteList or GeoIPList entry")
        tag = None
        count = 0
        for member, value in fields(message):
            if member == 1 and isinstance(value, memoryview):
                tag = value.tobytes().decode("ascii").upper()
            elif member == 2 and isinstance(value, memoryview):
                count += 1
        if not tag or tag in sizes:
            raise ValueError(f"missing or duplicate V2Ray group {tag!r}")
        sizes[tag] = count
    return sizes


def domain_value(kind, value):
    return value if kind == 1 else value.lower()


def prefix_address(packed, prefix):
    shift = len(packed) * 8 - prefix
    if shift < 0 or len(packed) not in (4, 16):
        raise ValueError("invalid CIDR in GeoIP asset")
    address = int.from_bytes(packed, "big")
    return ((address >> shift) << shift).to_bytes(len(packed), "big")


def rule_key(filename, rule):
    if filename == "geosite.dat":
        parts = list(fields(rule))
        values = dict(parts)
        kind = values.get(1, 0)
        name = domain_value(kind, bytes(values[2]).decode("utf-8"))
        attributes = frozenset(
            tuple(sorted((key, bytes(item) if isinstance(item, memoryview) else item) for key, item in fields(value)))
            for field, value in parts if field == 3
        )
        return kind, name, attributes
    values = dict(fields(rule))
    prefix = values.get(2, 0)
    return prefix_address(values[1], prefix), prefix


def unique_asset(filename, contents):
    """Remove equivalent members within each tag while retaining every tag."""
    output = bytearray()
    for _, group in fields(memoryview(contents)):
        seen = set()
        members = bytearray()
        for field, payload in fields(group):
            if field == 2:
                key = rule_key(filename, payload)
                if key in seen:
                    continue
                seen.add(key)
            members.extend(integer(field, payload) if isinstance(payload, int) else blob(field, payload))
        output.extend(blob(1, members))
    return output


def check_asset(data, info, filename):
    if len(data) != info["bytes"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
        raise ValueError(f"checksum mismatch for {filename}")


def load_snapshot(filename, manifest, source_dir):
    info = manifest["files"][filename]
    if source_dir is None:
        tls = ssl.create_default_context()
        system_certs = Path("/etc/ssl/cert.pem")
        if sys.platform == "darwin" and not tls.get_ca_certs() and system_certs.is_file():
            tls.load_verify_locations(cafile=system_certs)
        with urlopen(manifest["source"]["asset_base"] + filename, timeout=60, context=tls) as response:
            data = response.read(info["bytes"] + 1)
    else:
        data = (source_dir / filename).read_bytes()
    check_asset(data, info, filename)
    return data


def verified_assets(local_dir, source_dir=None):
    manifest_file = local_dir / "upstream.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    for filename, local_filename in FILES.items():
        profile = manifest["files"].get(filename)
        upstream = b""
        if profile:
            if set(profile["groups"]) != {UPSTREAM_TAG}:
                raise ValueError(f"only {UPSTREAM_TAG} may be imported from {filename}")
            original = load_snapshot(filename, manifest, source_dir)
            selected = []
            for field, group in fields(memoryview(original)):
                if field != 1 or not isinstance(group, memoryview):
                    raise ValueError(f"invalid group in {filename}")
                tag = next((bytes(value).decode("ascii").upper() for key, value in fields(group) if key == 1), "")
                if tag == UPSTREAM_TAG:
                    selected.append(blob(1, group))
            upstream = b"".join(selected)
            if group_sizes(upstream) != profile["groups"]:
                raise ValueError(f"upstream group index differs for {filename}")
        local = (local_dir / local_filename).read_bytes()
        check_asset(local, manifest["local_files"][local_filename], local_filename)
        if upstream and UPSTREAM_TAG in group_sizes(local):
            raise ValueError(f"duplicate group between upstream and local {filename}")
        yield filename, upstream, local


def merge_snapshot(local_dir, output, source_dir=None):
    outputs = {
        filename: unique_asset(filename, upstream + local)
        for filename, upstream, local in verified_assets(local_dir, source_dir)
    }
    output.mkdir(parents=True, exist_ok=True)
    for filename, data in outputs.items():
        (output / filename).write_bytes(data)
    (output / "upstream.json").write_bytes((local_dir / "upstream.json").read_bytes())


def main():
    parser = argparse.ArgumentParser(description="Merge the pinned Chocolate4U CATEGORY-IR group with the curated V2Ray assets.")
    parser.add_argument("--output", type=Path, default=ROOT / "v2ray-full", help="directory for the merged .dat files")
    parser.add_argument("--upstream-dir", type=Path, help="read the pinned geosite.dat from disk")
    args = parser.parse_args()
    try:
        merge_snapshot(ROOT / "dist" / "v2ray", args.output, args.upstream_dir)
    except (KeyError, OSError, ValueError) as error:
        print(f"V2Ray merge error: {error}", file=sys.stderr)
        return 1
    print(f"Merged assets: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
