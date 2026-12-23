# Heat sink

![Heat sink](picture.png)

A base plate, one tapered fin and a linear pattern whose pitch is an expression of the width, thickness and number of fins, plus mirrored mounting holes.

Bodies: 1. Bounding box: 80 x 60 x 27 mm. Volume: 43108 mm3.

## Prompt
Make a heat sink: base 80 x 60 x 5 with 4 mm corners, 11 tapered fins 22 high and 1.8 thick at the root spread over 60 mm, two 4.5 mm mounting holes on each side and a 0.8 chamfer underneath. The fin count must be a parameter and the spacing must follow it.

<div dir="rtl">

یک هیت‌سینک بساز: کف ۸۰ در ۶۰ در ۵ با گوشهٔ ۴، یازده پرهٔ مخروطی به ارتفاع ۲۲ و ضخامت پای ۱٫۸ در پهنای ۶۰، دو سوراخ نصب ۴٫۵ در هر طرف و پخ ۰٫۸ در زیر. تعداد پره پارامتر باشد و گام از روی آن حساب شود.

</div>

## Build it
Connected agent: paste the prompt. With the SDK, from the repository root:

```bash
python examples/build.py 07-heat-sink
```

Document: [`part.json`](part.json).
