# Planetary gear set, 4 : 1

![Planetary gear set, 4 : 1](picture.png)

Ring (54 teeth, internal, fixed), sun (18), three planets (18) and a carrier with pins and output shaft,
module 1.5. Every gear is one `gear` feature; the `phase` values follow the meshing rules in the
platform's guide so the teeth meet gaps. It shows the geometry only: no bearings, cover or strength
calculation. In the exported STEP we checked the cross-section at the top of the gears and found no
overlap (smallest gap about 0.09 mm); the gears are straight, so the section is the same along the width.

Bodies: 6. Bounding box: 102 x 102 x 32 mm. Volume: 69412 mm3.

The phases are numbers worked out for 18/18 teeth. If you change a tooth count, work them out again.

## Prompt
Design a 4:1 planetary gear set with module 1.5: sun 18 teeth, three planets of 18, internal ring of 54 fixed in a 102 mm disc with six 4.5 holes, face width 10. A carrier 1 mm below the gears holds the planets on 6 mm pins and has a 12 mm output shaft. Use gear features, set their phases so they mesh without overlapping, keep every part a separate body and check the body count.

<div dir="rtl">

یک گیربکس سیاره‌ای ۴ به ۱ با مدول ۱٫۵ طراحی کن: خورشیدی ۱۸ دندانه، سه سیاره‌ای ۱۸ دندانه و رینگ داخلی ۵۴ دندانهٔ ثابت در دیسکی به قطر ۱۰۲ با شش سوراخ ۴٫۵، پهنای دنده ۱۰. حاملی ۱ میلی‌متر پایین‌تر از دنده‌ها سیاره‌ای‌ها را روی پین ۶ نگه دارد و شفت خروجی ۱۲ داشته باشد. فاز دندانه‌ها طوری باشد که درگیر شوند و روی هم نیفتند، هر قطعه بدنهٔ جدا بماند و تعداد بدنه‌ها را بررسی کن.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 11-planetary-gearbox
```

Document: [`part.json`](part.json).
