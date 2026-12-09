# Iran Split Tunneling

[Search the Persian catalog](https://mahdigraph.github.io/iran-split-tunneling/) · [فارسی](README.md) · [Dataset statistics](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/stats.json) · [Contribute](CONTRIBUTING.md)

A curated list of Iranian service domains, wildcard rules, IP addresses, and CIDRs for **routing selected public services through Iranian egress**. The dataset is vendor-neutral and can be used to build routing policies for VPN clients, MikroTik RouterOS, and other routers.

Split tunneling lets selected destinations use a separate route. Iranian egress can be a direct Iranian ISP connection or a VPN tunnel terminating in Iran. The second option also works for users connecting from abroad. Banks, payment gateways, public services, and local media are common reasons to use a separate Iranian route.

Conventional Iran GeoIP datasets organize address space by geography. This project evaluates individual services for routing relevance. A service may behave differently for Iranian source IPs or qualify for different traffic pricing on a domestic connection. Hosting location alone is insufficient evidence for inclusion.

## Downloads

| File | Contents |
| --- | --- |
| [Full JSON](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/iran.json) · [Full TXT](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/all.txt) | Curated rules and the Chocolate4U CATEGORY-IR domain group |
| [Exact domains](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/domains.txt) · [Wildcards](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/wildcards.txt) | Separate hostname and subdomain rules |
| [IPv4](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/ipv4.txt) · [IPv6](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/ipv6.txt) | Individual IP addresses |
| [IPv4 CIDRs](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/ipv4-cidrs.txt) · [IPv6 CIDRs](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/ipv6-cidrs.txt) · [All CIDRs](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/ip-ranges.txt) | Curated Iranian IP prefixes |
| [GeoSite](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/v2ray/geosite.dat) · [GeoIP](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/v2ray/geoip.dat) | Combined V2Ray and Xray domain and IP assets |
| [Curated Iran JSON](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/iran.json) · [TXT](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/all.txt) | Reviewed rules with bilingual descriptions, sources, and routing necessity |
| [Statistics](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/stats.json) · [Published SHA-256](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/codex%2Fdownloads/SHA256SUMS) | Totals for the curated rules and checksums for the published files |

The combined JSON has one row per unique rule and keeps every tag in `entries[].groups`. `IR-SPLIT-TUNNELING` identifies the curated rules. `group_attributes` preserves attributes per group, and `catalog.upstream_matches` defines Chocolate4U rule types. The TXT inventory uses `keyword:` and `regexp:` for pattern rules. DAT members are deduplicated within each tag so groups remain independently usable.

The text files are also available for the [required](dist/required), [recommended](dist/recommended), and [unknown](dist/unknown) subsets. Text files contain one rule per line. Empty files are zero bytes. [Public hosting prefixes](https://mahdigraph.github.io/iran-split-tunneling/hosting/) are checked against operator registration and BGP announcements. Edit the [canonical dataset](data/entries.json) to change rules. Published outputs are generated from it.

| Necessity | Meaning |
| --- | --- |
| `required` | Evidence establishes that a specified feature or access path needs Iranian egress. |
| `recommended` | An Iranian route can provide a specific benefit, such as domestic traffic pricing or better performance. |
| `unknown` | The destination is publicly relevant, and its routing benefit or requirement remains unverified. |

## Use the rules

To select required and recommended rules, download the JSON and extract the rules for review or conversion into your client's format.

```sh
curl -fsSLo iran.json https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/iran.json
jq -c '.entries[] | select(.necessity == "required" or .necessity == "recommended") | {type, match, value}' iran.json
```

- **Domains and DNS.** An exact rule matches one full hostname. `*.example.com` matches one or more labels beneath the parent, such as `a.example.com` or `a.b.example.com`. Add a separate exact rule to cover `example.com`. DNS answers can change by network and over time. Routing a shared CDN address can also route unrelated services.
- **MikroTik RouterOS.** Import literal addresses and prefixes into the respective IPv4 or IPv6 address lists and use policy routing to select the Iranian path. A DNS name in an address list becomes address-based matching after resolution. Implement wildcard rules with a separate DNS or hostname matching mechanism that preserves their scope. [RouterOS address lists](https://manual.mikrotik.com/docs/firewall-and-quality-of-service/firewall/address-lists/)
- **WireGuard.** `AllowedIPs` maps outbound destinations to a WireGuard peer and also checks inbound source addresses. Use policy routing on your host or router to direct selected destinations away from a foreign tunnel. If the Iranian path itself uses WireGuard, its peer and route configuration must cover the relevant destinations. [WireGuard cryptokey routing](https://www.wireguard.com/#cryptokey-routing)
- **IPv4 and IPv6.** Check both families and DNS handling so an application does not fall back to an unintended default path.
- **Privacy and access.** A direct route can reveal your real public IP to the destination. Access, sign-in, payments, and playback also depend on the service, account, and network. Verify official payment hostnames independently of your routing rules.

## V2Ray and Xray

Place `ir-geosite.dat` and `ir-geoip.dat` in the client's asset directory. Use `ext:ir-geosite.dat:ir-split-tunneling` in a domain rule and `ext:ir-geoip.dat:ir-split-tunneling` in a separate IP rule. Choose the outbound tag for your Iranian route. [V2Ray routing documentation](https://www.v2fly.org/en_US/config/routing.html) · [Xray routing documentation](https://xtls.github.io/en/config/routing.html)

In the combined GeoSite, `category-ir` selects the Iranian domain group from Chocolate4U. The GeoIP download contains the project's curated addresses and prefixes. Run `python3 build.py` followed by `python3 site/build.py --full` to generate the downloads in `_site/`. GitHub Actions publishes them to `codex/downloads` so Raw links stay stable. Pass `--upstream-dir` with a local copy of the pinned `geosite.dat`, or run `python3 v2ray_data.py` to build the DAT files on their own. [Unified catalog](https://mahdigraph.github.io/iran-split-tunneling/#catalog) · [Upstream release and SHA-256](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/v2ray/upstream.json)

## Contribute

Fork the repository, edit [`data/entries.json`](data/entries.json), and submit a pull request. Contributions can add or correct public destinations, narrow overly broad routes, and report accessibility changes. [Contributor guide and categories](CONTRIBUTING.md) · [Private security and privacy reports](SECURITY.md)

Dataset material is licensed under [CC BY 4.0](data/LICENSE). Build code and documentation are licensed under [MIT](LICENSE).
