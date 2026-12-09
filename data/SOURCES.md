# منابع بالادستی دامنه‌ها

نشانی‌ها و نام مؤسسه‌ها از چند فهرست عمومی استخراج و به قواعد دقیق دامنه تبدیل شدند. برای هر ورودی، پیوند وب‌سایت عمومی و منابع مرتبط در فیلد `references` داده ثبت شده است.

- [Iran Hosted Domains](https://github.com/bootmortis/iran-hosted-domains/blob/646b6914b7b82ea4d52c112cb59d4ceb1f3ebbca/domains.txt) برای تطبیق نام دامنه با فهرست میزبانی ایران. [مجوز MIT](https://github.com/bootmortis/iran-hosted-domains/blob/43b6079ef7abee44cd572630f3bcaf4f19adcf08/LICENSE)
- [V2Fly Domain List Community](https://github.com/v2fly/domain-list-community/blob/9841dd80a8f23c0281e7c8f1d568037694b3b40c/data/category-ir) برای دامنه‌های موضوعی ایران. [مجوز MIT](https://github.com/v2fly/domain-list-community/blob/9841dd80a8f23c0281e7c8f1d568037694b3b40c/LICENSE)
- [Hipo University Domains](https://github.com/Hipo/university-domains-list/blob/90b1067126ef2726fb087b965dae5991a5a9777b/world_universities_and_domains.json) برای دامنه و نام دانشگاه‌ها. [مجوز MIT](https://github.com/Hipo/university-domains-list/blob/90b1067126ef2726fb087b965dae5991a5a9777b/LICENSE.txt)
- [IranianBanks](https://github.com/mehrnet/IranianBanks/blob/eaaa56ee8a9a777271bc375df100182aab44558d/data/banks.json) برای نشانی مؤسسه‌های بانکی. [مجوز MIT](https://github.com/mehrnet/IranianBanks/blob/eaaa56ee8a9a777271bc375df100182aab44558d/LICENSE)
- [Iranian Internal Domains](https://github.com/amirmojiry/IranianInternalDomains/blob/bc702e42628dcd1e0745665a8600c979dc086595/list.txt) برای پیدا کردن مقصدهای خدمات عمومی. [مجوز MIT](https://github.com/amirmojiry/IranianInternalDomains/blob/bc702e42628dcd1e0745665a8600c979dc086595/LICENSE)
- [Iranian Vue.js Companies](https://github.com/ms-fadaei/iranian-vuejs-companies/blob/a612e835da64b883d86ff2320e8f18f66913d196/README.md) برای پیدا کردن وب‌سایت شرکت‌ها و خدمات. [مجوز MIT](https://github.com/ms-fadaei/iranian-vuejs-companies/blob/a612e835da64b883d86ff2320e8f18f66913d196/LICENSE)
- [APIs made in Iran](https://github.com/MahdiMajidzadeh/APIs-made-in-Iran/blob/d3202931928e9bacc3f08aa9042cbf3fcefeca07/README.md) برای شناسایی دامنهٔ عمومی ارائه‌دهندگان خدمات. [مجوز MIT](https://github.com/MahdiMajidzadeh/APIs-made-in-Iran/blob/d3202931928e9bacc3f08aa9042cbf3fcefeca07/LICENSE)
- دایرکتوری‌های موضوعی و فهرست رسانه‌های فارسی برای یافتن نامزدهای خبری، آموزشی، درمانی، فروشگاهی و خدمات عمومی. [فهرست آرما](https://lordarma.com/links/) · [فهرست خبر فارسی](https://khabarfarsi.com/farsi-news-site) · [وب‌سایت‌های فارسی در Piperic](https://piperic.com/language/fa) · [فهرست خدمات رسیس](https://www.ressis.net/essential-websites-during-internet-outages/)

### روش بررسی

نشانی‌های تکراری، نام‌های مستعار قدیمی و مقصدهایی که قاعدهٔ زیردامنهٔ قبلی پوشش می‌داد، از اضافه‌ها کنار گذاشته شدند. برای شناسایی نشانی فعلی از وب‌سایت رسمی، پاسخ DNS عمومی و فهرست موضوعی یا سازمانی مرتبط استفاده شد. بعضی فهرست‌های بالا دادهٔ مشترک دارند، مانند استفادهٔ Iran Hosted Domains از V2Fly.

این بررسی نام میزبان و کاربرد عمومی را پوشش می‌دهد. وضعیت ضرورت خروجی ایران برای هر قاعده با شواهد مخصوص همان مسیر تعیین می‌شود.

برای گسترش پوشش وب فارسی، صفحهٔ عمومی فعال و پاسخ‌های A و AAAA هر نامزد بررسی شدند. نشانی‌های دارای صفحهٔ فارسی و پاسخ‌های عمومی با ثبت و موقعیت ایران پذیرفته شدند. مواردی مانند پنل یا سرور دانلود به استناد پیوند عمومی سایت اصلی بررسی شدند. حضور در یک دایرکتوری یا نتیجهٔ جست‌وجو فقط برای یافتن نامزدها به‌کار رفت.

### بررسی IP و ASN

[گزارش بررسی شبکه](network-audit.json) پاسخ‌های عمومی A و AAAA دریافت‌شده از Google Public DNS، Cloudflare و حل‌کنندهٔ سیستم را ثبت می‌کند. برای قواعد وایلدکارت، دامنهٔ پایه و میزبان‌های دقیقِ موجود بررسی می‌شوند. ثبت IP از آمار واگذاری RIRها و برای موارد اختلاف از RDAP گرفته می‌شود. موقعیت گزارش‌شده از [IP Geolocation by DB-IP](https://db-ip.com/db/lite.php)، نسخهٔ Country Lite تحت CC BY 4.0، و نگاشت اولیهٔ IP به ASN از [IPtoASN](https://iptoasn.com/) است. اعلان‌های بازه‌های افزوده‌شده با [RIPEstat](https://stat.ripe.net/docs/data-api/api-endpoints/routing-status) تطبیق داده می‌شوند.

برای گسترش وایلدکارت‌ها، پاسخ‌های دامنهٔ پایه و `www` و مشاهدات ثبت‌شدهٔ زیردامنه‌های شناخته‌شده بررسی شدند. قواعد جدید به دامنه‌های اختصاصی سرویس با پاسخ عمومی ایرانی تعلق دارند. دامنه‌های اشتراکی و موارد دارای شواهد میزبانی خارجی یا وضعیت مسیریابی متعارض از این گسترش کنار گذاشته شدند.

گزارش میان پاسخ ایرانی، پاسخ خارجی، ترکیب هر دو و اختلاف شواهد فرق می‌گذارد. برای مقصدهای پشت CDN، بررسی به لبهٔ عمومی‌ای مربوط است که DNS برمی‌گرداند. فایل ASN مبدأهای یکتای پاسخ‌های دارای شواهد ایرانی و ASN اپراتورهایی را دارد که ثبت RIPE و اعلان فعال BGP آن‌ها جداگانه تأیید شده‌اند. حدود بازه، ثبت ایرانی و کاربرد سازمانی یا میزبانی پیش از افزودن هر CIDR بررسی می‌شوند.

### خروجی V2Ray و Xray

فایل‌های `ir-geosite.dat` و `ir-geoip.dat` از دادهٔ گزینش‌شدهٔ پروژه و بر اساس تعریف Protobuf ابزار V2Ray تولید می‌شوند. [تعریف قالب GeoSite و GeoIP](https://github.com/v2fly/v2ray-core/blob/v5.57.0/app/router/routercommon/common.proto)

نسخهٔ کامل، فایل‌های بالادستی Chocolate4U را با SHA-256 نسخهٔ ثبت‌شده تطبیق می‌دهد و گروه‌های گزینش‌شده را به آن‌ها اضافه می‌کند. داده‌های بالادستی هنگام ساخت مستقیماً از منبع دریافت می‌شوند و تابع مجوزهای همان منابع‌اند. [نسخه و گروه‌های بالادستی](v2ray-upstream.json) · [مجوز پروژهٔ Chocolate4U](https://github.com/Chocolate4U/Iran-v2ray-rules/blob/676695ea3b4c95d5cf48a7c4e2e718bac5b8a099/LICENSE) · [منابع و مجوزهای دادهٔ Chocolate4U](https://github.com/Chocolate4U/Iran-v2ray-rules/blob/676695ea3b4c95d5cf48a7c4e2e718bac5b8a099/README.md#sources)

### Upstream MIT notices

The following copyright notices apply to material adapted from the respective upstream sources.

```text
Copyright (c) 2022 bootmortis
Copyright (c) 2018-2019 V2Ray
Copyright (c) 2014-2025 Hipo
Copyright (c) 2026 MehrNet (https://mehrnet.com)
Copyright (c) 2021 Amirhossein Mojiri Foroushani
Copyright (c) 2022 Mohammad Saleh Fadaei
Copyright (c) 2017 Hamed Saeedifard

MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
