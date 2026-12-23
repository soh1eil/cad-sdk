# Spur gear

![Spur gear](picture.png)

Module 2, 24 teeth, 20 degree pressure angle, with hub, bore and keyway. `make.py` computes the outline; each flank is a three-point arc through the involute, so it is not a manufacturing-grade profile.

Bodies: 1. Bounding box: 52 x 52 x 21 mm. Volume: 24071 mm3.

The document is generated: run `python make.py` here after changing it.

## Prompt
Make a spur gear, module 2, 24 teeth, 20 degree pressure angle, involute profile, 12 mm face width, with a 28 mm hub 9 mm high, a 12 mm bore and a 4 mm keyway. Compute the tooth outline as one sketch path.

<div dir="rtl">

یک چرخ‌دندهٔ ساده با مدول ۲، ۲۴ دندانه، زاویهٔ فشار ۲۰ درجه و پروفیل اینولوت بساز: پهنای دنده ۱۲، توپی ۲۸ به ارتفاع ۹، سوراخ ۱۲ با جای خار ۴. خط دور دندانه‌ها را در یک اسکچ حساب کن.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 10-spur-gear
```

Document: [`part.json`](part.json).
