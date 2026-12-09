<div dir="rtl">

# اسپلیت تانل ایران | Iran Split Tunneling

**[جست‌وجو در لیست دامنه‌های ایرانی](https://mahdigraph.github.io/iran-split-tunneling/)** · [آموزش اسپلیت تانل](https://mahdigraph.github.io/iran-split-tunneling/guide/) · [English](README.en.md) · [آمار مجموعه‌داده](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/stats.json) · [راهنمای مشارکت](CONTRIBUTING.md)

فهرست گزینش‌شدهٔ دامنه‌ها، زیردامنه‌ها، آدرس‌های IP و بازه‌های CIDR برای **مسیریابی سرویس‌های عمومی از مسیر خروجی ایران**. داده‌ها مستقل از ابزار مسیریابی‌اند و برای استفاده در برنامه‌های VPN، میکروتیک و سایر روترها منتشر می‌شوند.

اسپلیت تانلینگ یعنی برای مقصدهای منتخب مسیر جداگانه تعیین کنید. برای نمونه، می‌توان دسترسی به بانک‌ها، درگاه‌های پرداخت، خدمات دولتی و رسانه‌های ایرانی را از یک اتصال مستقیم به اپراتور ایرانی یا از یک تونل VPN با نقطهٔ خروج در ایران عبور داد. مسیر دوم برای کاربرانی که خارج از ایران‌اند نیز کاربرد دارد.

برخلاف فهرست‌های Iran GeoIP، معیار ورود به این مجموعه کاربرد سرویس و دلیل انتخاب خروجی ایران است. موقعیت سرور به‌تنهایی برای انتخاب مقصد کافی نیست. بعضی سرویس‌ها ممکن است بر اساس آی‌پی مبدأ رفتار متفاوتی داشته باشند. بعضی دیگر، مانند سرویس‌های پخش، ممکن است در شبکه‌های داخلی مشمول تعرفهٔ متفاوت شوند.

## دانلود

| فایل | محتوا |
| --- | --- |
| [JSON کامل](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/iran.json) | همهٔ قواعد پروژه و Chocolate4U در یک آرایه، همراه تگ گروه، نوع تطبیق و ویژگی‌ها |
| [TXT کامل](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/all.txt) | فهرست یکتای دامنه‌ها، وایلدکارت‌ها، الگوها، آدرس‌ها و بازه‌ها در یک فایل |
| [دامنه‌ها](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/domains.txt) · [زیردامنه‌ها](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/wildcards.txt) | قواعد دقیق و وایلدکارت در فایل‌های جدا |
| [IPv4](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/ipv4.txt) · [IPv6](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/ipv6.txt) | آدرس‌های منفرد |
| [بازه‌های IPv4](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/ipv4-cidrs.txt) · [بازه‌های IPv6](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/ipv6-cidrs.txt) · [همهٔ بازه‌ها](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/ip-ranges.txt) | بازه‌های CIDR هر دو منبع |
| [ASNها](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/asns.txt) · [گزارش شبکه](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/network-audit.json) | ASNهای یکتای پاسخ‌های ایرانی و اپراتورهای تأییدشده، همراه با شواهد تاریخ‌دار DNS، ثبت IP و اعلان BGP |
| [GeoSite کامل](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/v2ray/geosite.dat) · [GeoIP کامل](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/v2ray/geoip.dat) | دانلود مستقیم فایل‌های ادغام‌شده برای V2Ray و Xray |
| [قواعد منتخب ایران در JSON](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/iran.json) · [TXT](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/all.txt) | قواعد بررسی‌شده برای خروجی ایران و طبقه‌بندی ضرورت |
| [آمار](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/stats.json) · [SHA-256 فایل‌های سایت](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/refs/heads/codex/downloads/SHA256SUMS) | آمار گزینش ایران و جمع‌های کنترلی فایل‌های دانلودی |

در JSON کامل، `entries[].group` نام گروه است و تگ `IR-SPLIT-TUNNELING` قواعد گزینش‌شدهٔ پروژه را مشخص می‌کند. `catalog.upstream_matches` معنای نوع‌های Chocolate4U را نگه می‌دارد و اطلاعات منبع و مجوزها در `catalog.sources` آمده است. TXT یک فهرست یکتا بدون گروه‌بندی است و از پیشوندهای `keyword:` و `regexp:` برای الگوها استفاده می‌کند. برای انتخاب مسیر ایران یا اعمال گروه‌های مسدودسازی، گروه مربوط را از JSON یا DAT انتخاب کنید.

فایل‌های متنی در پوشه‌های [ضروری](dist/required)، [توصیه‌شده](dist/recommended) و [نامشخص](dist/unknown) نیز در دسترس‌اند. هر فایل متنی یک مقصد در هر خط دارد. فایل خالی یعنی هیچ مقصد تأییدشده‌ای در آن گروه وجود ندارد. [بازه‌های عمومی میزبانی](https://mahdigraph.github.io/iran-split-tunneling/hosting/) بر اساس ثبت عمومی اپراتور و اعلان BGP بررسی می‌شوند. [فایل دادهٔ اصلی](data/entries.json) قابل ویرایش است و فایل‌های انتشار از روی آن تولید می‌شوند.

| ضرورت | کاربرد |
| --- | --- |
| `required` · ضروری | برای دسترسی یا عملکرد مشخص سرویس، شواهد کافی برای ضرورت خروجی ایران وجود دارد. |
| `recommended` · توصیه‌شده | خروجی ایران می‌تواند مزیتی مانند تعرفهٔ داخلی، سرعت یا پایداری بهتر داشته باشد. |
| `unknown` · نامشخص | کاربرد عمومی مقصد بررسی شده ولی اثر یا ضرورت مسیر خروجی ایران هنوز روشن نیست. |

## استفاده در مسیریابی

برای انتخاب قواعد ضروری و توصیه‌شده، JSON را دانلود کنید و خروجی زیر را به‌عنوان ورودی ابزار تنظیم قواعد خود بررسی کنید.

```sh
curl -fsSLo iran.json https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/iran.json
jq -c '.entries[] | select(.necessity == "required" or .necessity == "recommended") | {type, match, value}' iran.json
```

- **دامنه و DNS**. قانون دقیق با کل نام دامنه تطبیق دارد. `*.example.com` زیردامنه‌هایی مانند `a.example.com` و `a.b.example.com` را پوشش می‌دهد. پوشش `example.com` به قانون جداگانه نیاز دارد. پاسخ DNS ممکن است با زمان یا شبکه تغییر کند. IP مشترک CDN می‌تواند ترافیک سرویس‌های دیگر را هم وارد همان مسیر کند.
- **MikroTik RouterOS**. برای ساخت آدرس لیست، IP و CIDR را با خانوادهٔ مناسب وارد کنید و مسیر خروجی ایران را در سیاست مسیریابی تعیین کنید. ورود یک نام DNS در آدرس‌لیست، تطبیق بر اساس IPهای حل‌شده ایجاد می‌کند. قواعد wildcard به DNS یا موتور تطبیق جداگانه‌ای نیاز دارند که همان معنای زیردامنه را پیاده کند. [راهنمای آدرس‌لیست RouterOS](https://manual.mikrotik.com/docs/firewall-and-quality-of-service/firewall/address-lists/)
- **WireGuard**. `AllowedIPs` مقصدهایی را تعیین می‌کند که به همتای WireGuard فرستاده می‌شوند. برای استثنا کردن مقصدها از تونل خارجی، سیاست مسیریابی سیستم‌عامل یا روتر را تنظیم کنید. اگر مسیر ایرانی خودش یک تونل WireGuard است، مقصدها باید در مسیر و تنظیمات همان همتا پوشش داده شوند. [مستندات WireGuard](https://www.wireguard.com/#cryptokey-routing)
- **IPv4 و IPv6**. مسیر و DNS هر دو خانواده را بررسی کنید. یک قانون IPv4 جلوی استفادهٔ برنامه از مسیر پیش‌فرض IPv6 را نمی‌گیرد.
- **حریم خصوصی**. خروج مستقیم ممکن است آی‌پی عمومی واقعی شما را به مقصد نشان دهد. خروجی ایران در دسترسی، ورود، پرداخت و پخش تضمین عمومی ایجاد نمی‌کند. نام میزبان و نشانی رسمی پرداخت را مستقل از قواعد مسیریابی بررسی کنید.

## V2Ray و Xray

فایل‌های `ir-geosite.dat` و `ir-geoip.dat` را در پوشهٔ فایل‌های دادهٔ کلاینت قرار دهید. برای دامنه‌ها از `ext:ir-geosite.dat:ir-split-tunneling` و برای IP از `ext:ir-geoip.dat:ir-split-tunneling` استفاده کنید. قاعدهٔ دامنه و IP را جداگانه در `routing.rules` قرار دهید و تگ خروجی مسیر ایران را انتخاب کنید. [راهنمای فارسی و نمونهٔ قابل کپی](https://mahdigraph.github.io/iran-split-tunneling/guide/#v2ray)

بیلد سایت فایل‌های JSON، TXT و DAT را در پوشهٔ `_site/` می‌سازد. GitHub Actions هنگام انتشار، فایل‌های کامل را در شاخهٔ `codex/downloads` به‌روز می‌کند تا لینک‌های Raw ثابت بمانند. برای ساخت آفلاین، مسیر فایل‌های اصلی همان نسخه را با `--upstream-dir` بدهید. [فهرست یکپارچه](https://mahdigraph.github.io/iran-split-tunneling/#catalog) · [گروه‌ها، نسخه و SHA-256 بالادست](https://raw.githubusercontent.com/MahdiGraph/iran-split-tunneling/main/dist/v2ray/upstream.json) · [آرشیو Chocolate4U](https://github.com/Chocolate4U/Iran-v2ray-rules/archive/40bb165ca3a830f7f3fc7b6eeb2703a1b613ce5b.zip)

```sh
python3 build.py
python3 site/build.py --full
```

برای ساخت فقط دو فایل DAT، `python3 v2ray_data.py` را اجرا کنید. در فایل‌های کامل تگ `ir-split-tunneling` قواعد این پروژه و تگ‌هایی مثل `ir` و `category-ir` گروه‌های بالادستی را انتخاب می‌کنند.

## مشارکت و مجوز

برای افزودن دامنهٔ یک بانک ایرانی، اصلاح یک درگاه پرداخت، گزارش تغییر دسترسی یا محدودتر کردن پوشش یک قانون، فایل [دادهٔ اصلی](data/entries.json) را ویرایش کنید و Pull Request بفرستید. [راهنمای دسته‌بندی و مشارکت](CONTRIBUTING.md) · [گزارش خصوصی](SECURITY.md)

داده‌ها تحت [CC BY 4.0](data/LICENSE) و کد و مستندات تحت [MIT](LICENSE) منتشر می‌شوند.

[منابع بالادستی و روش بررسی دامنه‌ها](data/SOURCES.md)

</div>
