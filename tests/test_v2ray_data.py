import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import v2ray_data as v2ray


def members(asset, code):
    for _, group in v2ray.fields(memoryview(asset)):
        if bytes(next(v2ray.fields(group))[1]).decode("ascii") == code:
            return [dict(v2ray.fields(rule)) for field, rule in v2ray.fields(group) if field == 2]
    raise AssertionError(f"missing {code}")


def profile(contents):
    return {
        "bytes": len(contents),
        "sha256": hashlib.sha256(contents).hexdigest(),
        "groups": v2ray.group_sizes(contents),
    }


class RoutingAssetsTest(unittest.TestCase):
    def test_domain_scope_and_necessity(self):
        data = v2ray.routing_assets([
            {"value": "paired.ir", "type": "domain", "necessity": "recommended"},
            {"value": "*.paired.ir", "type": "wildcard", "necessity": "unknown"},
            {"value": "*.suffix.ir", "type": "wildcard", "necessity": "unknown"},
            {"value": "literal.ir", "type": "domain", "necessity": "unknown"},
        ])["v2ray/ir-geosite.dat"]
        self.assertEqual(members(data, v2ray.TAG), [
            {1: 1, 2: rb"^.+\.suffix\.ir$"}, {1: 2, 2: b"paired.ir"}, {1: 3, 2: b"literal.ir"},
        ])
        self.assertEqual(members(data, v2ray.TAG + "-RECOMMENDED"), [{1: 3, 2: b"paired.ir"}])
        self.assertEqual(members(data, v2ray.TAG + "-UNKNOWN")[0], {1: 1, 2: rb"^.+\.paired\.ir$"})

    def test_ip_addresses_and_cidrs(self):
        data = v2ray.routing_assets([
            {"value": "1.2.3.4", "type": "ipv4", "necessity": "unknown"},
            {"value": "2001:4860::/32", "type": "ipv6_cidr", "necessity": "recommended"},
        ])["v2ray/ir-geoip.dat"]
        first, second = members(data, v2ray.TAG)
        self.assertEqual(first, {1: b"\x01\x02\x03\x04", 2: 32})
        self.assertEqual(second, {1: bytes.fromhex("20014860" + "00" * 12), 2: 32})

    def test_merge_preserves_upstream_groups_and_checks_integrity(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            upstream = root / "upstream"
            output = root / "out"
            upstream.mkdir()
            manifest = {"files": {}, "local_files": {}}
            expected = {}
            for filename, local_name in v2ray.FILES.items():
                original = v2ray.encode_group("IR", [b"original"])
                local = v2ray.encode_group(v2ray.TAG, [b"local"])
                (upstream / filename).write_bytes(original)
                (root / local_name).write_bytes(local)
                manifest["files"][filename] = profile(original)
                manifest["local_files"][local_name] = profile(local)
                expected[filename] = original + local
            (root / "upstream.json").write_text(json.dumps(manifest), encoding="utf-8")
            v2ray.merge_snapshot(root, output, upstream)
            for filename, contents in expected.items():
                self.assertEqual((output / filename).read_bytes(), contents)
            (upstream / "geoip.dat").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                v2ray.merge_snapshot(root, output, upstream)
