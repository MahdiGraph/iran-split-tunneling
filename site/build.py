"""Build the Persian GitHub Pages site from the checked distribution."""

import argparse
from html import escape
import hashlib
import json
from pathlib import Path
import shutil
from string import Template
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catalog_data import build_catalog

SOURCE = ROOT / "site"
OUTPUT = ROOT / "_site"
REPO = "https://github.com/MahdiGraph/iran-split-tunneling"
SITE = "https://mahdigraph.github.io/iran-split-tunneling/"
RAW_REPO = "https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/"
RAW = RAW_REPO + "main/dist/"
RAW_DOWNLOADS = RAW_REPO + "codex%2Fdownloads/"
CATEGORIES = {
    "banking": "بانکداری",
    "payment": "درگاه پرداخت",
    "finance": "خدمات مالی",
    "government": "دولتی",
    "healthcare": "سلامت و درمان",
    "insurance": "بیمه",
    "education": "آموزش",
    "ecommerce": "فروشگاه اینترنتی",
    "marketplace": "بازارگاه",
    "transportation": "حمل‌ونقل",
    "delivery": "پست و ارسال",
    "telecommunications": "مخابرات",
    "isp": "ارائه‌دهندهٔ اینترنت",
    "cdn": "شبکهٔ توزیع محتوا",
    "hosting": "میزبانی",
    "dns": "دی‌ان‌اس",
    "media": "رسانه",
    "streaming": "پخش آنلاین",
    "news": "خبر",
    "social": "شبکهٔ اجتماعی",
    "utilities": "خدمات شهری",
    "public-services": "خدمات عمومی",
    "other": "سایر",
}
TYPES = {
    "domain": "دامنهٔ دقیق",
    "wildcard": "قاعدهٔ زیردامنه",
    "ipv4": "آدرس IPv4",
    "ipv4_cidr": "بازهٔ IPv4",
    "ipv6": "آدرس IPv6",
    "ipv6_cidr": "بازهٔ IPv6",
}
NECESSITY = {
    "required": "ضروری",
    "recommended": "توصیه‌شده",
    "unknown": "نامشخص",
}
PAGES = {
    "banking": (
        "دامنهٔ بانک‌های ایرانی",
        "لیست دامنه بانک‌های ایرانی برای اسپلیت تانل",
        "جست‌وجوی دامنهٔ بانک‌ها و زیردامنه‌های اینترنت‌بانک ایران، همراه با محدودهٔ هر قاعده و منابع عمومی.",
        "دامنهٔ عمومی بانک و میزبان اینترنت‌بانک ممکن است جدا باشند. در این فهرست، نوع تطبیق هر قاعده مشخص است تا بتوانید مسیر خروجی ایران را برای مقصدهای بانکی انتخاب کنید.",
    ),
    "payment": (
        "درگاه‌های پرداخت",
        "لیست درگاه‌های پرداخت ایرانی برای اسپلیت تانل",
        "دامنه‌ها و زیردامنه‌های عمومی درگاه‌های پرداخت ایرانی، شاپرک و خدمات پذیرندگان برای تنظیم مسیر پرداخت.",
        "صفحهٔ پرداخت، رابط پذیرنده و تأیید تراکنش می‌توانند از میزبان‌های جداگانه استفاده کنند. محدوده و منبع هر قاعده را قبل از تنظیم مسیر پرداخت بررسی کنید.",
    ),
    "government": (
        "خدمات دولتی",
        "لیست دامنه سامانه‌های دولتی ایران برای اسپلیت تانل",
        "جست‌وجوی دامنه‌های خدمات دولتی ایران، از پنجرهٔ ملی دولت هوشمند و ثبت احوال تا سامانه‌های مالیاتی.",
        "درگاه دولتی اصلی و زیردامنه‌های ارائهٔ خدمات می‌توانند قواعد جداگانه داشته باشند. این صفحه مقصدهای عمومی را با دلیل انتخاب و شواهد هر مورد نشان می‌دهد.",
    ),
    "streaming": (
        "رسانه و پخش",
        "دامنه سرویس‌های پخش آنلاین ایران برای اسپلیت تانل",
        "دامنه‌ها و wildcardهای پخش آنلاین ایران برای تنظیم مسیر سرویس‌هایی مانند فیلیمو، آپارات و نماوا.",
        "تعرفهٔ ترافیک و کیفیت پخش می‌تواند به اپراتور و میزبان ویدئو وابسته باشد. طبقه‌بندی هر قاعده نشان می‌دهد برای انتخاب مسیر خروجی ایران چه شواهدی در دسترس است.",
    ),
    "hosting": (
        "بازه‌های IP میزبانی",
        "لیست رنج آی‌پی دیتاسنتر و میزبانی ایران",
        "جست‌وجو و دانلود بازه‌های IPv4 و IPv6 دیتاسنترها و شرکت‌های میزبانی ایران برای اسپلیت تانل و روترها.",
        "بازه‌های این صفحه با ثبت عمومی و اعلان مسیریابی شرکت‌های میزبانی تطبیق داده شده‌اند. یک بازهٔ اشتراکی می‌تواند چندین سرویس را پوشش دهد. برای انتخاب تنها یک سرویس، قاعدهٔ دامنه دقیق‌تر است.",
    ),
    "cdn": (
        "بازه‌های آی‌پی CDN",
        "لیست رنج آی‌پی و دامنه CDN ایران برای اسپلیت تانل",
        "جست‌وجوی بازه‌های آی‌پی و دامنه‌های شبکه توزیع محتوای ایران، همراه با منابع و نوع تطبیق هر قاعده.",
        "این صفحه بازه‌های عمومی و دامنه‌های شبکهٔ توزیع محتوا را نشان می‌دهد. در شبکه‌های Anycast، نقطهٔ اتصال به مسیر و اپراتور شما وابسته است.",
    ),
    "education": (
        "دانشگاه‌ها و آموزش",
        "فهرست دامنه دانشگاه‌های ایران و سامانه‌های آموزشی",
        "جست‌وجوی دامنهٔ دانشگاه‌ها، مراکز آموزش عالی، آموزش آنلاین و سامانه‌های آزمون ایران برای اسپلیت تانل.",
        "دامنهٔ رسمی مراکز آموزش عالی و خدمات آموزشی را با نام مؤسسه یا نشانی جست‌وجو کنید. نشانی جداگانهٔ سامانهٔ ثبت‌نام را می‌توانید به‌عنوان یک مقصد مستقل بررسی کنید.",
    ),
    "news": (
        "خبرگزاری‌ها و روزنامه‌ها",
        "فهرست دامنه خبرگزاری‌ها و روزنامه‌های ایران",
        "دامنهٔ خبرگزاری‌ها، روزنامه‌ها و رسانه‌های خبری ایران برای تنظیم مسیر جداگانه در VPN یا روتر.",
        "دامنهٔ رسمی هر رسانه به‌صورت یک مقصد دقیق در فهرست آمده است. جزئیات هر قاعده، منبع نشانی و وضعیت مسیر ایران را نشان می‌دهد.",
    ),
    "insurance": (
        "بیمه و تأمین اجتماعی",
        "فهرست دامنه شرکت‌های بیمه و تأمین اجتماعی ایران",
        "جست‌وجوی نشانی شرکت‌های بیمه، تأمین اجتماعی، بیمه سلامت و سامانه‌های بیمهٔ آنلاین برای اسپلیت تانل.",
        "برای یافتن مقصد مناسب، نام شرکت بیمه یا نشانی دقیق سامانهٔ استعلام و خدمات بیمه را جست‌وجو کنید.",
    ),
    "healthcare": (
        "خدمات سلامت",
        "فهرست دامنه سامانه‌های سلامت و نوبت‌دهی ایران",
        "دامنهٔ مقصدهای خدمات سلامت، نوبت‌دهی و مشاورهٔ آنلاین در ایران برای تنظیم مسیر اتصال.",
        "دامنه‌های این صفحه به سامانه‌های عمومی سلامت، نوبت‌دهی و مشاوره مربوط‌اند. می‌توانید نوع تطبیق، نشانی و منابع هر مورد را بررسی کنید.",
    ),
}
HOME = (
    "لیست دامنه‌های ایرانی برای اسپلیت تانل",
    "جست‌وجو و دانلود لیست دامنه‌های ایرانی برای اسپلیت تانل، میکروتیک و VPN. دامنه‌های بانکی، درگاه‌های پرداخت و خدمات دولتی همراه با JSON و منابع عمومی.",
    "دامنه، آی‌پی یا نام سرویس را جست‌وجو کنید و قواعد مسیریابی از خروجی ایران را ببینید.",
)
GUIDE = (
    "آموزش اسپلیت تانل در WireGuard، MikroTik و سایر ابزارها",
    "راهنمای فارسی اسپلیت تانل برای وایرگارد، میکروتیک RouterOS 7، ویندوز، لینوکس، اندروید، آیفون، OpenVPN و OpenWrt با نمونه تنظیمات و روش آزمون.",
)
SCRIPTS_AND_STYLES = ("site.css", "theme.js", "search.js", "guide.js", "catalog-utils.js", "upstream-worker.js")
CATALOG_FILES = (
    ("all.txt", "همهٔ دامنه‌ها و آی‌پی‌ها", "TXT"),
    ("iran.json", "همهٔ قواعد با گروه‌ها", "JSON"),
    ("domains.txt", "دامنه‌ها", "TXT"),
    ("wildcards.txt", "وایلدکارت‌ها", "TXT"),
    ("ipv4.txt", "آدرس‌های IPv4", "TXT"),
    ("ipv6.txt", "آدرس‌های IPv6", "TXT"),
    ("ipv4-cidrs.txt", "بازه‌های IPv4", "TXT"),
    ("ipv6-cidrs.txt", "بازه‌های IPv6", "TXT"),
    ("ip-ranges.txt", "بازه‌های هر دو خانواده", "TXT"),
    ("asns.txt", "فهرست ASN", "TXT"),
    ("network-audit.json", "گزارش بررسی شبکه", "JSON"),
    ("SHA256SUMS", "جمع‌های کنترلی", "SHA-256"),
)
FULL_FILES = (
    ("v2ray/geosite.dat", "دامنه‌های کامل V2Ray / Xray", "DAT"),
    ("v2ray/geoip.dat", "آی‌پی‌های کامل V2Ray / Xray", "DAT"),
    ("curated/all.txt", "گزینش‌شدهٔ ایران", "TXT"),
    ("curated/iran.json", "گزینش‌شدهٔ ایران", "JSON"),
)
LOCAL_V2RAY_FILES = (
    ("v2ray/ir-geosite.dat", "دامنه‌های V2Ray / Xray", "DAT"),
    ("v2ray/ir-geoip.dat", "آی‌پی‌های V2Ray / Xray", "DAT"),
)


def persian_number(count):
    return f"{count:,}".translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"))


def options(labels, keys):
    return "".join(
        f'<option value="{key}">{escape(label)}</option>'
        for key, label in labels.items() if key in keys
    )


def render_row(entry):
    value = escape(entry["value"])
    name = escape(entry["name_fa"] or entry["name"])
    group = escape(CATEGORIES[entry["category"]])
    kind = entry["type"]
    necessity = entry["necessity"]
    reason = escape(entry["reason_fa"] or entry["reason"])
    refs = "".join(
        f'<li><a href="{escape(link)}" dir="ltr" rel="noopener noreferrer">'
        f'{escape(link.split("/")[2])}</a></li>'
        for link in entry["references"]
    )
    refs_markup = f'<ul class="entry-sources" aria-label="منابع عمومی">{refs}</ul>' if refs else ""
    return f"""
        <div class="entry" data-entry="{kind}:{value}">
            <details>
                <summary>
                    <span class="entry-name">{name}<span class="entry-meta">{group}</span></span>
                    <span class="entry-address"><code dir="ltr">{value}</code><span class="entry-meta">{TYPES[kind]}</span></span>
                    <span class="badge {necessity}">{NECESSITY[necessity]}</span>
                    <span class="entry-toggle" aria-hidden="true"></span>
                </summary>
                <div class="entry-detail">
                    <p>{reason}</p>
                    {refs_markup}
                </div>
            </details>
            <button class="copy-link catalog-button" type="button" data-copy="{value}" aria-label="کپی {value}" hidden>کپی</button>
        </div>"""


def category_links(prefix, category, entries):
    markup = []
    for key, (label, _, _, _) in PAGES.items():
        if any(entry["category"] == key for entry in entries):
            current = ' aria-current="page"' if category == key else ""
            markup.append(f'<a href="{prefix}{key}/"{current}>{escape(label)}</a>')
    return "".join(markup)


def download_url(filename, prefix, raw_downloads):
    if not raw_downloads:
        return prefix + filename
    if filename.startswith("curated/"):
        return RAW + filename.removeprefix("curated/")
    return RAW_DOWNLOADS + filename


def render_catalog_files(prefix, full, raw_downloads):
    files = FULL_FILES if full else LOCAL_V2RAY_FILES
    return "".join(
        f'<div class="download-row">'
        f'<a href="{url}" download>{escape(label)} <bdi>{format_name}</bdi></a>'
        f'<button type="button" class="catalog-button" data-copy-link="{url}" '
        f'aria-label="کپی لینک {escape(label)}" hidden>کپی لینک</button>'
        f'</div>'
        for url, label, format_name in (
            (download_url(filename, prefix, raw_downloads), label, format_name)
            for filename, label, format_name in (*CATALOG_FILES, *files)
        )
    )


def dataset_jsonld(description, stats):
    text_lists = {
        "domain": "domains.txt", "wildcard": "wildcards.txt",
        "ipv4_cidr": "ipv4-cidrs.txt", "ipv6_cidr": "ipv6-cidrs.txt",
    }
    distributions = [{
        "@type": "DataDownload",
        "encodingFormat": "application/json",
        "contentUrl": RAW + "iran.json",
    }]
    distributions.extend(
        {"@type": "DataDownload", "encodingFormat": "text/plain", "contentUrl": RAW + name}
        for name in ["all.txt", "ip-ranges.txt", *(name for kind, name in text_lists.items() if stats["by_type"][kind])]
    )
    distributions.extend(
        {"@type": "DataDownload", "encodingFormat": "application/octet-stream", "contentUrl": RAW + "v2ray/" + name}
        for name in ("ir-geosite.dat", "ir-geoip.dat")
    )
    dataset = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "لیست دامنه‌های ایرانی برای اسپلیت تانل",
        "alternateName": "Iran Split Tunneling",
        "description": description,
        "url": SITE,
        "inLanguage": ["fa", "en"],
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "isAccessibleForFree": True,
        "creator": {"@type": "Person", "name": "MahdiGraph", "url": "https://github.com/MahdiGraph"},
        "spatialCoverage": {"@type": "Country", "name": "Iran"},
        "keywords": ["اسپلیت تانل ایران", "لیست دامنه‌های ایرانی", "روتینگ سایت‌های ایرانی", "MikroTik", "VPN"],
        "variableMeasured": ["Domain", "Wildcard", "IPv4", "IPv6", "CIDR", "Routing necessity"],
        "distribution": distributions,
    }
    contents = json.dumps(dataset, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{contents}</script>'


def render_head(template, prefix, title, description, canonical, crawl, asset_version, script, structured=""):
    script_type = 'type="module"' if script == "search.js" else "defer"
    page_script = f'<script {script_type} src="{prefix}{script}?v={asset_version}"></script>'
    return template.substitute(
        prefix=prefix,
        asset_version=asset_version,
        title=escape(title),
        description=escape(description),
        canonical=canonical,
        robots=crawl,
        structured=structured,
        page_script=page_script,
    )


def render_header(template, prefix, guide=False):
    return template.substitute(
        prefix=prefix,
        repo=REPO,
        catalog_link=prefix + "#catalog" if guide else "#catalog",
        contribute_link=prefix + "#contribute" if guide else "#contribute",
        guide_link="./" if guide else prefix + "guide/",
        guide_current=' aria-current="page"' if guide else "",
    )


def render_page(template, head, header, data, asset_version, catalog_index, upstream_counts, raw_downloads, category=None):
    entries = data["entries"]
    if category:
        label, title, description, intro = PAGES[category]
        shown = [entry for entry in entries if entry["category"] == category]
        prefix = "../"
        heading = label
        canonical = SITE + category + "/"
        structured = ""
        crawl = "index,follow" if shown else "noindex,follow"
    else:
        title, description, intro = HOME
        shown, prefix, canonical = entries, "./", SITE
        heading = "لیست دامنه‌های ایرانی <span>برای اسپلیت تانل</span>"
        structured = dataset_jsonld(description, data["stats"])
        crawl = "index,follow"

    groups = {entry["category"] for entry in shown}
    category_filter = (
        '<label class="filter">دسته <select name="category"><option value="">همهٔ دسته‌ها</option>'
        f'{options(CATEGORIES, groups)}</select></label>' if not category else ""
    )
    exact = sum(entry["type"] == "domain" for entry in shown)
    wild = sum(entry["type"] == "wildcard" for entry in shown)
    if category or not catalog_index:
        overview_label = "قواعد گزینش‌شدهٔ ایران"
        overview_count = len(shown)
        breakdown = (("دامنهٔ دقیق", exact), ("قاعدهٔ زیردامنه", wild), ("آدرس یا بازهٔ IP", len(shown) - exact - wild))
        group_filter = ""
        type_labels = TYPES
        type_keys = {entry["type"] for entry in shown}
    else:
        domains, addresses = upstream_counts
        overview_label = "قواعد یکتای فهرست"
        overview_count = len(shown) + domains + addresses
        breakdown = (("قواعد گزینش‌شدهٔ ایران", len(shown)), ("قواعد دامنهٔ افزوده‌شده", domains), ("قواعد IP افزوده‌شده", addresses))
        group_filter = (
            '<label class="filter catalog-group">منبع یا گروه <select name="group">'
            '<option value="">همهٔ قواعد</option>'
            '<option value="local">گزینش‌شدهٔ ایران</option>'
            '<option value="upstream">همهٔ گروه‌های Chocolate4U</option></select></label>'
        )
        type_labels = {"site": "همهٔ قواعد دامنه", "ip": "همهٔ قواعد IP", **TYPES, "pattern": "الگوی دامنه"}
        type_keys = type_labels
    return template.substitute(
        prefix=prefix,
        head=render_head(head, prefix, title, description, canonical, crawl, asset_version, "search.js", structured),
        header=render_header(header, prefix),
        heading=heading,
        intro=escape(intro),
        repo=REPO,
        current_category=category or "",
        manifest_url="" if category or not catalog_index else download_url(catalog_index, "./", raw_downloads),
        worker_url="" if category or not catalog_index else f"./upstream-worker.js?v={asset_version}",
        all_link=(
            f'<a href="{prefix}" class="all-link">همهٔ مقصدها</a>'
            if category else '<a href="./" aria-current="page">همهٔ مقصدها</a>'
        ),
        category_links=category_links(prefix, category, entries),
        catalog_files=render_catalog_files(prefix, bool(catalog_index), raw_downloads),
        downloads_note=(
            '<p>TXT فهرست یکتای نشانی‌هاست. برای انتخاب گروه‌های ایران، کشورهای دیگر یا مسدودسازی، از JSON یا DAT استفاده کنید.</p>'
            if catalog_index else ""
        ),
        count=persian_number(len(shown)),
        overview_label=overview_label,
        overview_count=persian_number(overview_count),
        overview_breakdown="".join(f"<div><dt>{escape(label)}</dt><dd>{persian_number(value)}</dd></div>" for label, value in breakdown),
        category_filter=category_filter,
        group_filter=group_filter,
        type_options=options(type_labels, type_keys),
        necessity_options=options(NECESSITY, {entry["necessity"] for entry in shown}),
        rows="".join(map(render_row, shown)),
        empty="hidden" if shown else "",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="build combined downloads from the pinned snapshot")
    parser.add_argument("--upstream-dir", type=Path, help="build combined downloads from verified local snapshot files")
    parser.add_argument("--raw-downloads", action="store_true", help="link to the published Raw GitHub downloads")
    args = parser.parse_args()
    full = args.full or args.upstream_dir is not None
    template = Template((SOURCE / "index.html").read_text(encoding="utf-8"))
    head = Template((SOURCE / "head.html").read_text(encoding="utf-8"))
    header = Template((SOURCE / "header.html").read_text(encoding="utf-8"))
    guide = Template((SOURCE / "guide.html").read_text(encoding="utf-8"))
    asset_version = hashlib.sha256(
        b"".join((SOURCE / path).read_bytes() for path in SCRIPTS_AND_STYLES)
    ).hexdigest()[:12]
    dataset_path = ROOT / "dist/iran.json"
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    OUTPUT.mkdir(exist_ok=True)
    for destination in (OUTPUT, OUTPUT / "curated"):
        shutil.copytree(dataset_path.parent, destination, dirs_exist_ok=True)
    catalog_index, upstream_counts = (
        build_catalog(data, dataset_path.parent / "v2ray", OUTPUT, args.upstream_dir) if full else ("", (0, 0))
    )
    (OUTPUT / "index.html").write_text(
        render_page(template, head, header, data, asset_version, catalog_index, upstream_counts, args.raw_downloads),
        encoding="utf-8", newline="\n",
    )
    for category in PAGES:
        directory = OUTPUT / category
        directory.mkdir(exist_ok=True)
        (directory / "index.html").write_text(
            render_page(template, head, header, data, asset_version, catalog_index, upstream_counts, args.raw_downloads, category),
            encoding="utf-8", newline="\n",
        )

    guide_url = SITE + "guide/"
    guide_dir = OUTPUT / "guide"
    guide_dir.mkdir(exist_ok=True)
    (guide_dir / "index.html").write_text(
        guide.substitute(
            head=render_head(head, "../", *GUIDE, guide_url, "index,follow", asset_version, "guide.js"),
            header=render_header(header, "../", guide=True),
            geosite="geosite.dat" if full else "ir-geosite.dat",
            geoip="geoip.dat" if full else "ir-geoip.dat",
            curated_download_root=RAW if args.raw_downloads else "../curated/",
            v2ray_download_root=download_url("v2ray/", "../", args.raw_downloads),
        ),
        encoding="utf-8",
        newline="\n",
    )

    upstream_dir = OUTPUT / "upstream"
    upstream_dir.mkdir(exist_ok=True)
    shutil.copyfile(SOURCE / "upstream.html", upstream_dir / "index.html")

    found = {entry["category"] for entry in data["entries"]}
    links = [SITE, guide_url] + [f"{SITE}{category}/" for category in PAGES if category in found]
    locations = "\n".join(f"  <url><loc>{escape(link)}</loc></url>" for link in links)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{locations}\n</urlset>\n'
    (OUTPUT / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")
    (OUTPUT / "fonts").mkdir(exist_ok=True)
    for asset in (*SCRIPTS_AND_STYLES, "fonts/Vazirmatn.woff2", "fonts/OFL.txt"):
        shutil.copyfile(SOURCE / asset, OUTPUT / asset)
    print(f"Built {len(links)} indexable Persian pages from {len(data['entries'])} rules.")


if __name__ == "__main__":
    main()
