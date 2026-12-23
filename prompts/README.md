# Prompts

- [English](en.md)
- [فارسی](fa.md)

## Writing a good prompt
A good prompt says what a machinist would need to know.

1. **Purpose.** "A bracket that holds a 40 mm pipe under a shelf" lets the agent choose sensibly.
2. **Sizes with units.** Say what is fixed and what the agent may choose.
3. **What it touches.** Bolt sizes, hole positions, bearing or shaft numbers, neighbouring parts.
4. **How it is made.** 3D printing, milling or sheet cutting change wall thickness, radii and clearances.
5. **Parameters.** Name the sizes you want to edit later in the browser.
6. **Checks.** Ask for a render, the size and the body count, and for the assumptions to be listed.

A heavy part can take minutes. "running" is not an error: the agent waits (`wait_for_build`, or the same
call again) and does not resend the change. A tool that answers status "running" is called again with the
same arguments.

Work in rounds: get the main shape, look at it, then ask for changes ("make the wall 3 mm",
"move the holes 5 mm outwards"). Point at things by direction (top, front, the +X side).
The platform does not replace engineering judgement: ask for calculations to be shown and check them.

<div dir="rtl">

## نوشتن پرامپت خوب
پرامپت خوب همان چیزی را می‌گوید که سازندهٔ قطعه لازم دارد.

1. **کاربرد.** «براکتی که لولهٔ ۴۰ میلی‌متری را زیر قفسه نگه دارد» به دستیار کمک می‌کند درست انتخاب کند.
1. **اندازه با واحد.** بگویید چه چیزی ثابت است و چه چیزی را خودش انتخاب کند.
1. **درگیری با بقیه.** اندازهٔ پیچ، جای سوراخ‌ها، شمارهٔ بلبرینگ یا قطر شفت و قطعه‌های کناری.
1. **روش ساخت.** چاپ سه‌بعدی، فرزکاری یا برش ورق، ضخامت دیواره و شعاع‌ها و لقی را عوض می‌کند.
1. **پارامترها.** اندازه‌هایی را که بعداً می‌خواهید در مرورگر تغییر دهید نام ببرید.
1. **بررسی.** تصویر، اندازهٔ کلی، تعداد بدنه‌ها و فهرست فرض‌ها را بخواهید.

ساخت قطعهٔ سنگین ممکن است چند دقیقه طول بکشد. پاسخ «running» خطا نیست: دستیار منتظر می‌ماند
(`wait_for_build` یا تکرار همان فراخوانی) و تغییر را دوباره نمی‌فرستد. ابزاری که وضعیت «running» بدهد با همان ورودی‌ها دوباره صدا زده می‌شود.

مرحله‌ای کار کنید: اول شکل اصلی را بگیرید، نگاه کنید و بعد تغییر بخواهید («دیواره ۳ میلی‌متر شود»،
«سوراخ‌ها ۵ میلی‌متر بیرون‌تر بروند»). جاها را با جهت نشان دهید (بالا، جلو، سمت ‎+X‎).
سامانه جای قضاوت مهندسی را نمی‌گیرد: بخواهید محاسبه‌ها نوشته شوند و خودتان کنترلشان کنید.

</div>
