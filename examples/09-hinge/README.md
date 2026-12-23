# Hinge with pin

![Hinge with pin](picture.png)

Two leaves with alternating knuckles and a headed pin: three separate bodies with 0.3 mm axial gaps and 0.2 mm radial play. Whether a printed copy turns freely depends on your printer.

Bodies: 3. Bounding box: 72.2 x 64 x 12 mm. Volume: 18435 mm3.

## Prompt
Make a hinge 70 long with two 3 mm leaves reaching 32 mm from the axis and five alternating knuckles of 6 mm radius. A separate 5 mm pin with a head goes through, with 0.2 mm radial play and 0.3 mm gaps between knuckles. Three countersunk screw holes per leaf. The three parts must stay separate bodies.

<div dir="rtl">

یک لولا به طول ۷۰ بساز با دو لنگهٔ ۳ میلی‌متری که هرکدام ۳۲ از محور فاصله بگیرد و پنج بند یک‌درمیان به شعاع ۶. یک پین جدای ۵ میلی‌متری سردار با لقی شعاعی ۰٫۲ از آن رد شود و بین بندها ۰٫۳ فاصله باشد. هر لنگه سه سوراخ پیچ خزینه‌دار داشته باشد. سه قطعه بدنه‌های جدا بمانند.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 09-hinge
```

Document: [`part.json`](part.json).
