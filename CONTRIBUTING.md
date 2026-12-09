# Contributing / مشارکت

Contributions to public Iranian routing destinations are welcome. Fork this
repository, edit [`data/entries.json`](data/entries.json), and open a pull
request. Include a category, a concrete explanation, and public references.
Suggest removals, reduced rule scope, or revised classifications when a service
changes. Use the [issue chooser](https://github.com/MahdiGraph/iran-split-tunneling/issues/new/choose)
for public reports and the [security policy](SECURITY.md) for private reports.

برای افزودن، حذف یا اصلاح یک مقصد عمومی، مخزن را فورک کنید، فایل
[`data/entries.json`](data/entries.json) را ویرایش کنید و Pull Request بفرستید.
دسته، دلیل و منبع عمومی را اضافه کنید. برای ضرورت خروجی ایران شواهد قابل بررسی
ارائه کنید. برای دادهٔ حساس از [مسیر گزارش خصوصی](SECURITY.md) استفاده کنید.

برای دامنهٔ اختصاصی سرویس، پس از بررسی DNS عمومی، دامنهٔ دقیق و قاعدهٔ زیردامنه
را کنار هم ثبت کنید. برای دامنهٔ اشتراکی، پاسخ‌های ترکیبی ایران و خارج، یا
زیردامنه‌هایی که نیاز مسیریابی متفاوتی دارند، قواعد دقیق را ثبت کنید.

## Evidence and scope / شواهد و دامنهٔ پوشش

- **`required`** needs public supporting evidence about the specific hostname,
  network, or feature. An operator statement or credible comparative results
  across Iranian and non-Iranian egress can support the claim. Record enough
  context to distinguish checkout, merchant APIs, sign-in, and general access.
- **`recommended`** needs a concrete expected benefit, such as documented
  domestic traffic pricing or observed improvements across plausible routes.
- **`unknown`** preserves uncertainty where the service is public and there is
  a clear reason to consider Iranian routing. Use this when ownership or the
  provider's public service is established but the routing benefit is unclear.
- For a public service on its own registered domain, keep the exact hostname
  and normally include a wildcard for its subdomains after checking the
  operator and public DNS. Use exact rules for shared hosting suffixes, mixed
  domestic and foreign endpoints, or features with distinct routing needs.
  Include IPs or CIDRs only when evidence establishes a public routing use case.
  Registry allocation, geolocation, and DNS answers alone provide insufficient
  evidence. Use only public sources and factual identifiers that may be shared.
- For public hosting prefixes, check the announced BGP origin, the provider's
  registry assignment, and evidence that the operator serves the Iranian
  hosting market. Document domestic routing benefits with their conditions.
  Shared hosting prefixes can carry unrelated traffic. Keep individual servers,
  tenant assignments, and unidentified suballocations out of the dataset.
- Keep private and personal hosts, unpublished administration services,
  private resolver details, credentials, and raw diagnostics out of issues and
  contributions.

## Schema / ساختار داده

The [JSON Schema](schema/entries.schema.json) defines the versioned structure.
The offline builder additionally checks routing semantics, scope, duplicates,
and output consistency.

| Field | Meaning |
| --- | --- |
| `value` | Hostname, `*.hostname`, literal IP, or CIDR with a decimal prefix length. |
| `type` | `domain`, `wildcard`, `ipv4`, `ipv4_cidr`, `ipv6`, or `ipv6_cidr`. |
| `match` | `exact` for a hostname or literal IP, `subdomains` for a wildcard, or `cidr` for a prefix. |
| `name`, `name_fa` | Service name in English and Persian. Use `null` if the Persian label is unavailable. |
| `category` | One value from the categories below. |
| `necessity` | `required`, `recommended`, or `unknown`. |
| `reason`, `reason_fa` | Why the public destination is relevant for Iranian routing. Use `null` if the Persian explanation is unavailable. |
| `references` | Array of public HTTP(S) URLs. Include supporting evidence for `required`. |
| `last_verified` | Date the cited evidence or reported routing behavior was last reviewed, in `YYYY-MM-DD`. Use `null` for an unknown date. The reason and references establish what was reviewed. |

Exact hostnames match only their complete name. Wildcards match one or more
whole labels below the parent and exclude the parent itself. For example,
`*.example.com` matches `a.example.com` and `a.b.example.com`. An exact entry
for `example.com` is needed to cover that name. The schema has three match
modes, `exact`, `subdomains`, and `cidr`.

The build lowercases hostnames, strips a single DNS root dot, and emits ASCII
Punycode for names that round-trip through Python's IDNA codec. Unicode names
that would change meaning under its IDNA 2003 mapping are rejected. IP addresses
and networks use canonical notation. CIDRs with host bits set are rejected, as
are prefixes broader than IPv4 /16 or IPv6 /32. Special-purpose ranges are
excluded, along with IPv6 outside global unicast space. See the
[IANA IPv4 registry](https://www.iana.org/assignments/iana-ipv4-special-registry)
and the [IANA IPv6 registry](https://www.iana.org/assignments/iana-ipv6-special-registry).

The offline [Public Suffix List](vendor/publicsuffix/README.md) prevents
wildcards spanning a known registry or shared-platform suffix. Review for
excessive scope is still required. Equal destination coverage and overlaps
with different necessity classifications are validation errors. Overlapping
rules with the same necessity retain their original coverage.

### Categories / دسته‌ها

| Value | English | فارسی |
| --- | --- | --- |
| `banking` | Banks and online banking | بانک‌ها و بانکداری آنلاین |
| `payment` | Card networks, gateways, and payment providers | شبکه‌های کارتی، درگاه‌ها و خدمات پرداخت |
| `finance` | Investment, exchanges, and other financial services | سرمایه‌گذاری، صرافی و دیگر خدمات مالی |
| `government` | National and local government services | خدمات دولتی و اداری |
| `healthcare` | Care, prescriptions, and patient services | درمان، نسخه و خدمات بیماران |
| `insurance` | Social and commercial insurance | بیمه‌های اجتماعی و تجاری |
| `education` | Schools, universities, and testing platforms | مدارس، دانشگاه‌ها و سامانه‌های آزمون |
| `ecommerce` | Online retailers | فروشگاه‌های اینترنتی |
| `marketplace` | Multi-seller markets, comparison sites, and classifieds | بازارگاه‌ها، مقایسهٔ قیمت و آگهی‌ها |
| `transportation` | Ride-hailing, transit, and tickets | تاکسی اینترنتی، حمل‌ونقل و بلیت |
| `delivery` | Postal, courier, and fulfillment services | پست، پیک و خدمات ارسال |
| `telecommunications` | Mobile and fixed-line operators | اپراتورهای موبایل و تلفن ثابت |
| `isp` | Internet service providers | ارائه‌دهندگان خدمات اینترنت |
| `cdn` | Content delivery networks | شبکه‌های توزیع محتوا |
| `hosting` | Hosting and cloud services | میزبانی و خدمات ابری |
| `dns` | Public DNS services | خدمات عمومی دی‌ان‌اس |
| `media` | General digital media | رسانه‌های دیجیتال عمومی |
| `streaming` | Live and on-demand streaming | پخش زنده و محتوای درخواستی |
| `news` | News publishers and agencies | رسانه‌های خبری و خبرگزاری‌ها |
| `social` | Messaging and social platforms | پیام‌رسان‌ها و شبکه‌های اجتماعی |
| `utilities` | Electricity, water, and gas services | خدمات برق، آب و گاز |
| `public-services` | Other public-interest service portals | دیگر درگاه‌های خدمات عمومی |
| `other` | Relevant services outside the listed categories | خدمات مرتبط خارج از دسته‌های موجود |

## Local checks and merges / آزمون محلی و ادغام

Use Python 3.11 or newer. The build and tests run offline with the standard library.

```sh
python3 build.py
python3 -m unittest discover -s tests -v
python3 build.py --check
(cd dist && shasum -a 256 -c SHA256SUMS)
```

For a data contribution, commit only `data/entries.json`. The pull request
workflow can generate exports in its temporary checkout. Maintainers regenerate
and commit `dist/` before merging a data change so the public download paths stay
current. Pushes to `main` and manual runs require committed outputs to match
the source. Changes that update `dist/` in a pull request must pass the same
strict check.

## Persian website / وب‌سایت فارسی

After `python3 build.py`, run `python3 site/build.py` to render the catalog and sitemap from `dist/iran.json`. Preview with `python3 -m http.server --directory _site`. The verified `main` workflow publishes the generated site to [GitHub Pages](https://mahdigraph.github.io/iran-split-tunneling/).

The locally served [Vazirmatn](https://github.com/rastikerdar/vazirmatn/tree/v33.003) font uses the [SIL Open Font License](site/fonts/OFL.txt).

Data contributions use [CC BY 4.0](data/LICENSE). Code and documentation
contributions use [MIT](LICENSE). The vendored public suffix rules retain their
[upstream license](vendor/publicsuffix/LICENSE).
