import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import build

SCHEMA = build.read_json(build.ROOT / "schema/entries.schema.json")
ENTRY_SCHEMA = SCHEMA["$defs"]["entry"]


def entry(value="example.com", kind="domain", **metadata):
    return {
        "value": value,
        "type": kind,
        "match": build.TYPES_TO_MATCH[kind],
        "name": "Example Service",
        "name_fa": "سرویس نمونه",
        "category": "public-services",
        "necessity": "unknown",
        "reason": "Synthetic fixture.",
        "reason_fa": None,
        "references": [],
        "last_verified": None,
        **metadata,
    }


class DomainTests(unittest.TestCase):
    def test_normalizes_case_and_root_dot(self):
        self.assertEqual(build.normalize_domain("ABC.Example.COM."), "abc.example.com")

    def test_idna_as_unicode_and_punycode(self):
        self.assertEqual(build.normalize_domain("مثال.example.com"), "xn--mgbh0fb.example.com")
        self.assertEqual(build.normalize_domain("XN--MGBH0FB.example.com"), "xn--mgbh0fb.example.com")
        with self.assertRaises(ValueError):
            build.normalize_domain("faß.example.com")

    def test_rejects_malformed_domains(self):
        for value in (
            "example.com..", "localhost", "http://example.com", "example.com/a",
            "example.com:443", "-bad.example.com", "bad_.example.com",
            "example..com", "*.example.com", "a" * 64 + ".example.com",
            "xn--a.example.com", "192.0.2.1", "host.example.local",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build.normalize_domain(value)

    def test_wildcard_public_suffix_rules(self):
        example_rules = ({"example.com"}, {"example.net"}, {"exception.example.net"})
        with patch.object(build, "public_suffix_rules", return_value=example_rules):
            self.assertTrue(build.is_public_suffix("example.com"))
            self.assertTrue(build.is_public_suffix("tenant.example.net"))
            self.assertFalse(build.is_public_suffix("exception.example.net"))
            self.assertFalse(build.is_public_suffix("service.example.com"))

    def test_wildcard_scope_and_type(self):
        with patch.object(build, "EXAMPLE_DOMAINS", set()):
            self.assertEqual(
                build.validate_entry(entry("*.Example.com.", "wildcard"), ENTRY_SCHEMA)[0]["value"],
                "*.example.com",
            )
            with self.assertRaisesRegex(ValueError, "wildcard must"):
                build.validate_entry(entry("example.com", "wildcard"), ENTRY_SCHEMA)
            with self.assertRaisesRegex(ValueError, "incorrect match"):
                build.validate_entry(entry("*.example.com", "wildcard", match="exact"), ENTRY_SCHEMA)
        self.assertEqual(list(build.parent_domains("a.b.example.com")), ["b.example.com", "example.com", "com"])
        self.assertNotIn("example.com", build.parent_domains("example.com"))

    def test_rejects_documentation_domains_in_production(self):
        with self.assertRaisesRegex(ValueError, "documentation hostnames"):
            build.validate_entry(entry("www.example.com"), ENTRY_SCHEMA)


class IPTests(unittest.TestCase):
    # Documentation networks let positive parser fixtures avoid real endpoints.
    @patch.object(build, "SPECIAL_NETWORKS", {4: (), 6: ()})
    def test_valid_addresses_and_cidr_normalization(self):
        for value, kind, expected in (
            ("192.0.2.10", "ipv4", "192.0.2.10"),
            ("192.0.2.0/24", "ipv4_cidr", "192.0.2.0/24"),
            ("2001:0DB8:0000:0000::0002", "ipv6", "2001:db8::2"),
            ("2001:0DB8:0000::/48", "ipv6_cidr", "2001:db8::/48"),
        ):
            with self.subTest(value=value):
                self.assertEqual(build.parse_ip(value, kind)[0], expected)

    def test_rejects_wrong_family_and_bad_cidrs(self):
        for value, kind in (
            ("192.0.2.1", "ipv6"), ("2001:db8::2", "ipv4"),
            ("192.0.2.23/24", "ipv4_cidr"), ("2001:db8::1/48", "ipv6_cidr"),
            ("192.0.2.0/255.255.255.0", "ipv4_cidr"), ("192.0.2.0/024", "ipv4_cidr"),
            ("192.0.2.0/99", "ipv4_cidr"), ("2001:db8::2%eth0", "ipv6"),
            ("192.000.2.1", "ipv4"), ("192.0.2.0/24", "ipv4"),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build.parse_ip(value, kind)

    def test_rejects_nonpublic_and_broad_rules(self):
        for value, kind, issue in (
            ("192.0.2.1", "ipv4", "special-use"),
            ("198.51.100.0/24", "ipv4_cidr", "special-use"),
            ("192.0.0.0/16", "ipv4_cidr", "special-use"),
            ("192.0.0.0/8", "ipv4_cidr", "too broad"),
            ("2001:db8::1", "ipv6", "special-use"),
            ("3fff::/32", "ipv6_cidr", "special-use"),
            ("::1", "ipv6", "global unicast"),
            ("ff02::1", "ipv6", "global unicast"),
            ("2000::/3", "ipv6_cidr", "too broad"),
        ):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, issue):
                build.parse_ip(value, kind)


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        examples = patch.object(build, "EXAMPLE_DOMAINS", set())
        examples.start()
        self.addCleanup(examples.stop)
        self.root = Path(self.tmp.name)
        self.source = self.root / "entries.json"

    def load(self, entries):
        self.source.write_bytes(build.json_bytes({"schema_version": 1, "entries": entries}))
        return build.load_entries(self.source, SCHEMA)

    def test_duplicate_and_conflicting_metadata(self):
        original = entry()
        for other, issue in (
            (entry("Example.COM."), "duplicate entry"),
            (entry("example.com", necessity="recommended"), "conflicting metadata"),
        ):
            with self.subTest(issue=issue), self.assertRaisesRegex(ValueError, issue):
                self.load([original, other])

    def test_duplicate_json_keys_and_invalid_schema_version(self):
        self.source.write_text('{"schema_version":1,"schema_version":1,"entries":[]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            build.load_entries(self.source, SCHEMA)
        self.source.write_text('{"schema_version":true,"entries":[]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "version 1 dataset"):
            build.load_entries(self.source, SCHEMA)

    def test_wildcard_excludes_apex_and_overlaps_subdomains(self):
        wildcard = entry("*.example.com", "wildcard", necessity="recommended")
        self.assertEqual(len(self.load([wildcard, entry()])), 2)
        for kind, value in (("domain", "a.b.example.com"), ("wildcard", "*.b.example.com")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "overlapping rules"):
                self.load([wildcard, entry(value, kind)])

    @patch.object(build, "SPECIAL_NETWORKS", {4: (), 6: ()})
    def test_network_overlap_and_single_host_equivalence(self):
        subnet = entry("192.0.2.0/24", "ipv4_cidr")
        address = entry("192.0.2.1", "ipv4")
        self.assertEqual(len(self.load([subnet, address])), 2)
        with self.assertRaisesRegex(ValueError, "conflicting necessity"):
            self.load([subnet, {**address, "necessity": "recommended"}])
        with self.assertRaisesRegex(ValueError, "duplicate coverage"):
            self.load([address, entry("192.0.2.1/32", "ipv4_cidr")])

    def test_classification_evidence_and_metadata(self):
        for necessity in ("required", "recommended", "unknown"):
            item = entry(necessity=necessity, references=["https://example.com/evidence"])
            self.assertEqual(self.load([item])[0]["necessity"], necessity)
        for item, issue in (
            (entry(necessity="required"), "supporting public reference"),
            (entry(necessity="maybe"), "invalid necessity"),
            (entry(necessity=[]), "invalid necessity"),
            (entry(category="misc"), "invalid category"),
            (entry(last_verified="2026-02-30"), "valid calendar date"),
            (entry(references=["https://user@example.com"]), "without credentials"),
            (entry(references=["https://example.com", "https://example.com"]), "duplicate reference"),
            (entry(name=""), "non-empty"),
            (entry(internal_note="unexpected"), "entry fields"),
        ):
            with self.subTest(issue=issue), self.assertRaisesRegex(ValueError, issue):
                self.load([item])

    @patch.object(build, "SPECIAL_NETWORKS", {4: (), 6: ()})
    def test_distribution_statistics_and_checksums(self):
        fixture = [
            entry("example.com", necessity="recommended"),
            entry("*.example.com", "wildcard"),
            entry("192.0.2.1", "ipv4", necessity="required", references=["https://example.com/"]),
            entry("192.0.2.0/24", "ipv4_cidr", necessity="required", references=["https://example.com/"]),
            entry("2001:db8::2", "ipv6"),
            entry("2001:db8:1::/48", "ipv6_cidr", necessity="recommended"),
        ]
        outputs, stats = build.distribution(self.load(fixture), SCHEMA)
        self.assertEqual(stats["total_entries"], 6)
        self.assertEqual(stats["by_type"], dict.fromkeys(build.TYPES_TO_MATCH, 1))
        self.assertEqual(stats["by_necessity"], {"required": 2, "recommended": 2, "unknown": 2})
        self.assertEqual(stats["by_category"]["public-services"], 6)
        self.assertEqual(stats["by_category"]["banking"], 0)
        self.assertEqual(json.loads(outputs["iran.json"])["stats"], json.loads(outputs["stats.json"]))
        self.assertEqual(outputs["required/ipv4.txt"], b"192.0.2.1\n")
        self.assertEqual(outputs["ip-ranges.txt"], b"192.0.2.0/24\n2001:db8:1::/48\n")
        self.assertEqual(outputs["all.txt"], b"*.example.com\n192.0.2.0/24\n192.0.2.1\n2001:db8:1::/48\n2001:db8::2\nexample.com\n")
        self.assertEqual(outputs["required/all.txt"], b"192.0.2.0/24\n192.0.2.1\n")
        self.assertEqual(outputs["unknown/ipv4.txt"], b"")
        self.assertEqual(outputs, build.distribution(self.load(list(reversed(fixture))), SCHEMA)[0])
        hashes = dict(line.split("  ", 1)[::-1] for line in outputs["SHA256SUMS"].decode("ascii").splitlines())
        self.assertEqual(set(hashes), outputs.keys() - {"SHA256SUMS"})
        for path, digest in hashes.items():
            self.assertEqual(digest, hashlib.sha256(outputs[path]).hexdigest())

    def test_network_audit_exports_sorted_distinct_asns(self):
        entries = self.load([entry()])
        audit = {"schema_version": 1, "asns": ["AS202319", "AS48434"]}
        outputs, _ = build.distribution(entries, SCHEMA, audit)
        self.assertEqual(outputs["asns.txt"], b"AS48434\nAS202319\n")
        self.assertEqual(json.loads(outputs["network-audit.json"]), audit)
        with self.assertRaisesRegex(ValueError, "duplicate ASNs"):
            build.distribution(entries, SCHEMA, {**audit, "asns": ["AS48434", "AS48434"]})

    def test_catalog_index_includes_upstream_counts(self):
        entries = self.load([entry()])
        snapshot = {
            "source": {"release": "snapshot"},
            "files": {"geosite.dat": {"rule_count": 3}},
        }
        outputs, _ = build.distribution(entries, SCHEMA, v2ray_upstream=snapshot)
        dataset = json.loads(outputs["iran.json"])
        self.assertEqual(dataset["entries"], entries)
        self.assertEqual(dataset["catalog"]["source_rule_count"], 4)
        self.assertEqual(dataset["catalog"]["sources"]["chocolate4u"]["rule_counts"]["geoip.dat"], 0)
        self.assertEqual(dataset["catalog"]["sources"]["chocolate4u"]["manifest"], "v2ray/upstream.json")

    def test_check_mode_detects_stale_files_without_writing(self):
        dist = self.root / "dist"
        outputs, _ = build.distribution(self.load([entry()]), SCHEMA)
        with self.assertRaisesRegex(ValueError, "missing or stale"):
            build.update_distribution(dist, outputs, check=True)
        self.assertFalse(dist.exists())
        build.update_distribution(dist, outputs, check=False)
        build.update_distribution(dist, outputs, check=True)
        changed = dist / "domains.txt"
        changed.write_text("stale\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "domains.txt"):
            build.update_distribution(dist, outputs, check=True)
        self.assertEqual(changed.read_bytes(), b"stale\n")
        (dist / "unexpected.txt").touch()
        with self.assertRaisesRegex(ValueError, "unexpected files"):
            build.update_distribution(dist, outputs, check=False)

    def test_cli_build_and_check(self):
        for name in ("data", "schema", "vendor"):
            shutil.copytree(build.ROOT / name, self.root / name)
        for name in ("build.py", "v2ray_data.py"):
            shutil.copyfile(build.ROOT / name, self.root / name)
        script = self.root / "build.py"
        for flags, status in ((["--check"], 1), ([], 0), (["--check"], 0)):
            result = subprocess.run([sys.executable, str(script), *flags], capture_output=True, text=True)
            self.assertEqual(result.returncode, status, result.stderr)


if __name__ == "__main__":
    unittest.main()
