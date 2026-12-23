# Spur gear

![Spur gear](picture.png)

Module 2, 24 teeth, 20 degree pressure angle: one `gear` feature (a true involute, with 0.05 mm backlash), plus a hub, bore and keyway. Module, tooth count and width are parameters. No strength calculation was done.

Bodies: 1. Bounding box: 52 x 52 x 21 mm. Volume: 24348 mm3.

## Prompt
Make a spur gear, module 2, 24 teeth, 20 degree pressure angle, involute profile, 12 mm face width, with a 28 mm hub 9 mm high, a 12 mm bore and a 4 mm keyway. Use the gear feature and keep module and tooth count as parameters.

<div dir="rtl">

یک چرخ‌دندهٔ ساده با مدول ۲، ۲۴ دندانه، زاویهٔ فشار ۲۰ درجه و پروفیل اینولوت بساز: پهنای دنده ۱۲، توپی ۲۸ به ارتفاع ۹، سوراخ ۱۲ با جای خار ۴. از فیچر چرخ‌دنده استفاده کن و مدول و تعداد دندانه پارامتر باشند.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 10-spur-gear
```

Document: [`part.json`](part.json).
