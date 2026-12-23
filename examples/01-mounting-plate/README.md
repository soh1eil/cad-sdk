# Mounting plate

![Mounting plate](picture.png)

A rounded plate with four counterbored holes, a centre slot and a chamfered bottom. A sketch, an extrude, a hole feature, a cut and a chamfer: the smallest complete part.

Bodies: 1. Bounding box: 100 x 60 x 8 mm. Volume: 42377 mm3.

## Prompt
Make a mounting plate 100 x 60 x 8 mm with 8 mm corner radius. Four M6 counterbored holes (6.6 through, 11 x 4 counterbore) 10 mm in from the edges, a 40 x 10 slot in the middle along X, and a 0.6 mm chamfer on the bottom edges. Make width, height, thickness, hole inset and hole diameter parameters.

<div dir="rtl">

یک صفحهٔ نصب ۱۰۰ در ۶۰ و ضخامت ۸ میلی‌متر با گوشه‌های گرد به شعاع ۸ بساز. چهار سوراخ خزینه‌دار استوانه‌ای برای M6 (سوراخ ۶٫۶ سرتاسری، خزینه ۱۱ به عمق ۴) به فاصلهٔ ۱۰ از لبه‌ها، یک شیار ۴۰ در ۱۰ در وسط در راستای X، و پخ ۰٫۶ روی لبه‌های زیر. طول، عرض، ضخامت، فاصلهٔ سوراخ و قطر سوراخ پارامتر باشند.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 01-mounting-plate
```

Document: [`part.json`](part.json).
