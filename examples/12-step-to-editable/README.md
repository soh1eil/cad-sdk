# A STEP file turned into an editable part

![Rebuilt boss plate](picture.png)

[`boss-plate.step`](boss-plate.step) was written outside the platform by a short script on an open-source CAD kernel, not by a
commercial CAD program: a rounded plate, a boss with a counterbored bore and four holes. Uploading it and asking for a **rebuild** gave
ordinary features with parameters ([`part.json`](part.json)) instead of one frozen solid.

In our run all 19 of 19 faces came back editable and the volume matched the exact import (59914.8 mm3).
This is a simple prismatic part: **files from other CAD programs often stay partly not editable**, and
those regions remain exact geometry. Read `report["bodies"]` before relying on the result. Parameter names
and labels are chosen by the server and may need renaming.

## Do it
```bash
python examples/step_to_part.py                 # this file
python examples/step_to_part.py my-part.step    # yours
```
TypeScript: `npm run example:step` in [`typescript/`](../../typescript).

## Prompt
Attach or point to the file, then:

```
Upload this STEP file to a new project and import it with mode "rebuild". Tell me per body how much is
editable, compare the volume with the exact import, and only then add the features to the model.
```

<div dir="rtl">

```
این فایل STEP را در یک پروژهٔ تازه بارگذاری کن و با حالت «rebuild» وارد کن. برای هر بدنه بگو چه مقدار قابل ویرایش است، حجم را با ورود دقیق مقایسه کن و بعد فیچرها را به مدل اضافه کن.
```

</div>
