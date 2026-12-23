# Pipe flange

![Pipe flange](picture.png)

A half section revolved about Z, one counterbored bolt hole repeated around the circle, then a neck fillet and chamfers.

Bodies: 1. Bounding box: 120 x 120 x 32 mm. Volume: 162313 mm3.

## Prompt
Make a pipe flange: outer diameter 120, plate 14 thick, hub 66 diameter with total height 32, bore 42. Six counterbored 11 mm bolt holes on a 92 mm circle. 3 mm fillet at the neck, 1.5 mm chamfer on the rim, 2 mm on the bore. The number of bolts must be a parameter.

<div dir="rtl">

یک فلنج لوله بساز: قطر بیرونی ۱۲۰، ضخامت صفحه ۱۴، گلویی به قطر ۶۶ با ارتفاع کل ۳۲ و سوراخ مرکزی ۴۲. شش سوراخ پیچ ۱۱ با خزینهٔ استوانه‌ای روی دایره‌ای به قطر ۹۲. فیلت ۳ در گلویی، پخ ۱٫۵ روی لبهٔ بیرونی و ۲ روی سوراخ. تعداد پیچ‌ها پارامتر باشد.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 03-pipe-flange
```

Document: [`part.json`](part.json).
