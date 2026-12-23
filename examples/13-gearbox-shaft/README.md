# Gearbox input shaft with bolts and calculations

![Gearbox input shaft](picture.png)

A stepped shaft with a keyed output end and a flange; a 40-tooth, module 3 wheel held by six M8 screws
with washers and nuts; two 6204 bearings and a 6x6 key. The shaft and wheel are ordinary features, the
rest comes from the part library.

Bodies: 23. Bounding box: 86 x 126 x 126 mm. Volume: 273006 mm3.

## Calculations
Assumed duty: 40 N*m at 960 rpm. Assumed material: Sut 570 MPa, Sy 310 MPa. The bearing load rating
(12.8 kN) is an assumed catalogue value: use your maker's.

| What | Calculator | Result of the run |
|---|---|---|
| Output end, torsion | `shaft_combined_stress` | von Mises 60.5 MPa, safety factor 5.1 |
| Fatigue at the bearing seat | `shaft_fatigue` | safety factor 5.3 |
| Key | `key_stress` | bearing pressure 92.6 of 100 MPa allowed: the tightest point (1.08) |
| Bolts in shear | `bolt_shear` | 6.3 MPa per bolt |
| Bolt preload | `bolt_preload` | 15.9 kN, about 25 N*m tightening torque |
| Bearing life | `bearing_life` | the platform marks this result **unconfirmed** |

`check_model` answered `PARTIAL`: no errors and both assertions hold (no interference, 12 holes of 9 mm),
but gaps and thin walls were not checked because no limits were given. The key's dimensions come from a
single source and are marked as not confirmed. This is an example, not a verified design: axial location of
the wheel and bearings, the gear teeth and the housing were not worked out.

## Prompt
Design the input shaft of a small gearbox for 40 N*m at 960 rpm: a keyed output end, two 6204 bearings,
and a flange that a 40-tooth module 3 gear wheel is bolted to with six M8 screws. Take screws, washers,
nuts, bearings and the key from the part library, calculate shaft, key, bolts and bearing life, check the
model, and list every assumption.

<div dir="rtl">

محور ورودی یک گیربکس کوچک را برای ۴۰ نیوتن‌متر در ۹۶۰ دور طراحی کن: سر خروجی با خار، دو بلبرینگ 6204 و فلنجی که چرخ‌دندهٔ ۴۰ دندانه با مدول ۳ با شش پیچ M8 به آن بسته شود. پیچ، واشر، مهره، بلبرینگ و خار را از کتابخانهٔ قطعه بردار، محور و خار و پیچ‌ها و عمر بلبرینگ را محاسبه کن، مدل را بررسی کن و همهٔ فرض‌ها را بنویس.

</div>

## Build it
From the repository root:

```bash
python examples/gear_shaft.py
```
Scripts: [`gear_shaft.py`](../gear_shaft.py), [`gear-shaft.ts`](../../typescript/examples/gear-shaft.ts).
