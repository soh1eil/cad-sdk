# Stepped shaft with keyway

![Stepped shaft with keyway](picture.png)

A turned profile revolved about X, a keyway cut from an offset plane, fillets at the steps and chamfers at the ends.

Bodies: 1. Bounding box: 120 x 36 x 36 mm. Volume: 82769 mm3.

## Prompt
Design a stepped shaft along X: 25 mm diameter for 35 mm, then 36 mm for 55 mm, then 22 mm for 30 mm. A keyway 10 wide, 5 deep and 38 long with round ends in the middle step, 1.5 mm fillets at the steps and 1.5 mm chamfers at both ends. All diameters and lengths as parameters.

<div dir="rtl">

یک شفت پله‌دار در راستای X طراحی کن: قطر ۲۵ به طول ۳۵، سپس قطر ۳۶ به طول ۵۵ و سپس قطر ۲۲ به طول ۳۰. روی پلهٔ میانی جای خار به عرض ۱۰، عمق ۵ و طول ۳۸ با دو سر گرد، فیلت ۱٫۵ در پله‌ها و پخ ۱٫۵ در دو سر. همهٔ قطرها و طول‌ها پارامتر باشند.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 04-shaft-keyway
```

Document: [`part.json`](part.json).
