<div dir="rtl">

# سامانهٔ CAD: دستیار هوشمند شما قطعه طراحی می‌کند و شما تماشا می‌کنید

فارسی | [English](README.md)

[cad.soheil-dev.ir](https://cad.soheil-dev.ir) یک سامانهٔ CAD آنلاین است. دستیار هوشمند خودتان را با MCP به آن وصل می‌کنید؛ دستیار قطعهٔ پارامتریک را مرحله‌به‌مرحله می‌سازد؛ شما هر مرحله را زنده و سه‌بعدی در مرورگر می‌بینید، اندازه‌ها را تغییر می‌دهید و خروجی (STEP، STL، 3MF و قالب‌های دیگر) را دانلود می‌کنید. رابط سایت فارسی است.

![گیربکس سیاره‌ای ساخته‌شده در سامانه](examples/11-planetary-gearbox/picture.png)

این مخزن بخش عمومی کار است: کتابخانهٔ [Python](python) و [TypeScript](typescript)، [قطعه‌های نمونه](examples)، [پرامپت‌های آماده](prompts/fa.md)، صفحهٔ [کار چند دستیار روی یک پروژه](docs/sub-agents.md) و یک [مهارت (skill)](skills/cad-parts/SKILL.md) برای دستیارها. کد خود سامانه در این مخزن نیست.

## اتصال در دو دقیقه

در سایت حساب لازم دارید (حساب با دعوت‌نامه ساخته می‌شود). همهٔ برنامه‌ها همین یک نشانی را می‌گیرند:

</div>

```
https://api.cad.soheil-dev.ir/mcp
```

<div dir="rtl">

برنامه صفحه‌ای از همین سایت را باز می‌کند؛ اگر لازم بود وارد شوید و «اجازه می‌دهم» را بزنید.

| برنامه | با این سامانه آزموده شده؟ |
|---|---|
| Claude Code | بله، کار کرده است |
| claude.ai | بله، کار کرده است |
| ChatGPT | **آزموده نشده** |
| Codex | **آزموده نشده** |
| برنامه‌های دیگر MCP | **آزموده نشده** |

نام دکمه‌ها در برنامه‌های دیگر تغییر می‌کند؛ گام‌ها بر اساس راهنمای آن‌ها در دسامبر ۲۰۲۶ نوشته شده است.

### Claude Code

</div>

```bash
claude mcp add --transport http --scope user cad https://api.cad.soheil-dev.ir/mcp
claude mcp login cad
```

<div dir="rtl">

اگر نسخهٔ شما دستور <span dir="ltr">`mcp login`</span> را ندارد، داخل Claude Code دستور <span dir="ltr">`/mcp`</span> را بزنید، `cad` را انتخاب کنید و وارد شوید.

### claude.ai

1. صفحهٔ <https://claude.ai/customize/connectors> را باز کنید و **Add** و سپس **Add custom connector** را بزنید.
1. نشانی را بچسبانید، **Continue** را بزنید، روش ورود را **OAuth** بگذارید و **Add** را بزنید.
1. دکمهٔ **Connect** را بزنید و اجازه دهید.

در حساب‌های Team و Enterprise اول مالک سازمان آن را اضافه می‌کند.

### ChatGPT (آزموده نشده)

1. در نسخهٔ وب صفحهٔ <https://chatgpt.com/plugins> را باز کنید، **+** و سپس **Add custom MCP server** را بزنید.
1. نامی بدهید، نشانی را در **Server URL** بچسبانید، **OAuth** را انتخاب کنید، هشدار را بپذیرید و **Create as a plugin** را بزنید.
1. افزونه را نصب کنید، اجازه دهید و در گفت‌وگو با `@` صدایش بزنید.

امکان افزودن سرور سفارشی به طرح حساب و تنظیمات سازمان شما بستگی دارد.

### Codex (آزموده نشده)

</div>

```bash
codex mcp add cad --url https://api.cad.soheil-dev.ir/mcp
codex mcp login cad
```

<div dir="rtl">

### برنامه‌های دیگر MCP (آزموده نشده)

برنامه باید Streamable HTTP و ورود OAuth را پشتیبانی کند. نمونهٔ تنظیم:

</div>

```json
{ "mcpServers": { "cad": { "type": "http", "url": "https://api.cad.soheil-dev.ir/mcp" } } }
```

<div dir="rtl">

اگر برنامه‌تان صفحهٔ ورود باز نمی‌کند، پایین صفحهٔ <https://cad.soheil-dev.ir/agents> یک **پیوند خصوصی** بسازید و آن را به جای نشانی بالا بدهید (ورود خاموش باشد). این پیوند مثل رمز است: [SECURITY.md](SECURITY.md) را بخوانید.

### اولین درخواست

> با ابزار cad یک پروژه بساز: فلنجی به قطر ۸۰ و ضخامت ۱۰ میلی‌متر با سوراخ مرکزی به قطر ۳۰ و چهار سوراخ M6 روی دایره‌ای به قطر ۶۰. اندازه‌ها را پارامتر کن و آخر کار تصویرش را بررسی کن.

دستیار پیوند پروژه را می‌دهد؛ بازش کنید و تماشا کنید.

## چه چیزهایی می‌سازد

افزون بر اسکچ، اکستروژن، سوراخ، فیلت، پوسته و الگو، این‌ها را هم روی سامانهٔ زنده ساخته‌ایم: چرخ‌دندهٔ اینولوت (خارجی، داخلی و مارپیچ)، فنر فشاری، رزوهٔ خارجی و سوراخ رزوه‌دار، قاب جوشی از قوطی، اسکچ قیددار (`csketch`)، ورق‌کاری (دیواره و لبهٔ خم) و ورود فایل STEP (بدنهٔ دقیق، یا بازسازی به مدل قابل ویرایش). راهنمای سامانه فیچرهای دیگری هم دارد که ما آزمایش نکرده‌ایم.

## ساخت‌های طولانی

ساخت قطعهٔ سنگین ممکن است چند دقیقه طول بکشد. پاسخ <span dir="ltr">`build: "running"`</span> **خطا نیست**: تغییر ذخیره شده است. دستیار باید `wait_for_build` را صدا بزند (یا همان فراخوانی خواندن، تصویر یا خروجی را تکرار کند که به همان کار در حال اجرا می‌پیوندد) و تغییر را دوباره نفرستد.

## استفاده در برنامه‌نویسی

</div>

```bash
pip install "cadclient[live] @ git+https://github.com/soh1eil/cad-sdk.git#subdirectory=python"
```

```python
import os
from cadclient import Client, ops

client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])   # your private link
project = client.create_project("Plate")
state = client.apply_changes(project.id, [ops.add_features(
    {"id": "sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": 80, "h": 40}]},
    {"id": "body", "type": "extrude", "sketch": "sk", "distance": 8})])
state = client.wait_for_build(project.id, state.version)   # "running" is not a failure
print(state.ok, project.url)
client.export_to_file(project.id, "step", ".")
```

<div dir="rtl">

جزئیات در [python/](python/README.md) و [typescript/](typescript/README.md) است.

## مهارت برای دستیار

پوشهٔ [`skills/cad-parts`](skills/cad-parts/SKILL.md) ترتیب کار و دام‌های رایج را به دستیار یاد می‌دهد. برای Claude Code آن را در <span dir="ltr">`~/.claude/skills/cad-parts/`</span> کپی کنید.

## دانستنی‌ها

- **فایل STEP:** از راه نشانی بارگذاری تا ۲۰ مگابایت (در آزمایش ما ۱۹ مگابایت پذیرفته و ۲۱ مگابایت رد شد). اگر فایل داخل خود فراخوانی MCP به صورت base64 فرستاده شود، درخواست بزرگ‌تر از حدود ۴ مگابایت رد می‌شود، پس این راه فقط برای فایل‌های حدود ۳ مگابایت است.
- **بازسازی:** فایل‌های برنامه‌های دیگر اغلب تا بخشی غیرقابل‌ویرایش می‌مانند. گزارش را بخوانید.
- **SolidWorks و CATIA:** سامانه فایل STEP (AP242) می‌سازد و هر فایل را با دوباره‌خواندن بررسی می‌کند. باز شدن فایل‌ها در SolidWorks یا CATIA واقعی **هنوز تأیید نشده است**. خروجی `solidworks` (ماکرو) آزمایشی است و روی SolidWorks واقعی آزموده نشده.
- استحکام و ساخت‌پذیری قطعه‌ای که دستیار طراحی می‌کند تأیید نشده است. پیش از ساخت خودتان بررسی کنید.

## مجوز

محتوای این مخزن با مجوز [MIT](LICENSE) است. خود سامانهٔ میزبانی‌شده را شامل نمی‌شود.

</div>
