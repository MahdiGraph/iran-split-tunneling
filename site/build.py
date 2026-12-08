"""Build the Persian GitHub Pages site from the checked distribution JSON."""

from html import escape
import hashlib
import json
from pathlib import Path
import shutil
from string import Template

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site"
OUTPUT = ROOT / "_site"
REPO = "https://github.com/MahdiGraph/iran-split-tunneling"
SITE = "https://mahdigraph.github.io/iran-split-tunneling/"
RAW = "https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/"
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
}
HOME = (
    "لیست دامنه‌های ایرانی برای اسپلیت تانل",
    "جست‌وجو و دانلود لیست دامنه‌های ایرانی برای اسپلیت تانل، میکروتیک و VPN. دامنه‌های بانکی، درگاه‌های پرداخت و خدمات دولتی همراه با JSON و منابع عمومی.",
    "دامنه، آی‌پی یا نام سرویس را جست‌وجو کنید و قواعد مسیریابی از خروجی ایران را ببینید.",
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


def dataset_jsonld(description, stats):
    text_lists = {
        "domain": "domains.txt", "wildcard": "wildcards.txt",
        "ipv4_cidr": "ipv4-cidrs.txt", "ipv6_cidr": "ipv6-cidrs.txt",
    }
    distributions = [{
        "@type": "DataDownload",
        "encodingFormat": "application/json",
        "contentUrl": SITE + "iran.json",
    }]
    distributions.extend(
        {"@type": "DataDownload", "encodingFormat": "text/plain", "contentUrl": RAW + name}
        for kind, name in text_lists.items() if stats["by_type"][kind]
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


def render_page(template, data, asset_version, category=None):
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
    addresses = len(shown) - exact - wild
    return template.substitute(
        prefix=prefix,
        asset_version=asset_version,
        title=escape(title),
        description=escape(description),
        heading=heading,
        intro=escape(intro),
        canonical=canonical,
        robots=crawl,
        structured=structured,
        repo=REPO,
        current_category=category or "",
        all_link=(
            f'<a href="{prefix}" class="all-link">همهٔ مقصدها</a>'
            if category else '<a href="./" aria-current="page">همهٔ مقصدها</a>'
        ),
        category_links=category_links(prefix, category, entries),
        count=persian_number(len(shown)),
        exact=persian_number(exact),
        wild=persian_number(wild),
        addresses=persian_number(addresses),
        category_filter=category_filter,
        type_options=options(TYPES, {entry["type"] for entry in shown}),
        necessity_options=options(NECESSITY, {entry["necessity"] for entry in shown}),
        rows="".join(map(render_row, shown)),
        empty="hidden" if shown else "",
    )


def main():
    template = Template((SOURCE / "index.html").read_text(encoding="utf-8"))
    asset_version = hashlib.sha256(
        (SOURCE / "site.css").read_bytes() + (SOURCE / "search.js").read_bytes()
    ).hexdigest()[:12]
    dataset_path = ROOT / "dist/iran.json"
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "index.html").write_text(render_page(template, data, asset_version), encoding="utf-8", newline="\n")
    for category in PAGES:
        directory = OUTPUT / category
        directory.mkdir(exist_ok=True)
        (directory / "index.html").write_text(render_page(template, data, asset_version, category), encoding="utf-8", newline="\n")

    found = {entry["category"] for entry in data["entries"]}
    links = [SITE] + [f"{SITE}{category}/" for category in PAGES if category in found]
    locations = "\n".join(f"  <url><loc>{escape(link)}</loc></url>" for link in links)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{locations}\n</urlset>\n'
    (OUTPUT / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")
    for filename in ("iran.json", "domains.txt", "wildcards.txt", "ip-ranges.txt"):
        shutil.copyfile(dataset_path.with_name(filename), OUTPUT / filename)
    (OUTPUT / "fonts").mkdir(exist_ok=True)
    for asset in ("site.css", "search.js", "fonts/Vazirmatn.woff2", "fonts/OFL.txt"):
        shutil.copyfile(SOURCE / asset, OUTPUT / asset)
    print(f"Built {len(links)} indexable Persian pages from {len(data['entries'])} rules.")


if __name__ == "__main__":
    main()
