# STEP export with its report

The [bearing housing](../06-bearing-housing/) is built, checked and exported as STEP (AP242). The platform
reads the exported file back and reports the result; [`report.json`](report.json) is what one run
answered: one valid solid, re-imported, with a volume error of about 2e-14.

The report says `"tested_in_solidworks": false`: the file has not been opened in SolidWorks or CATIA.
`check_model` answered `PARTIAL` here too (gaps and thin walls need limits), so it is not a full check.

## Prompt
Build the bearing housing, check it, export it as STEP and tell me what the validation report says,
including anything that was not checked.

<div dir="rtl">

پایهٔ یاتاقان را بساز، بررسی کن، خروجی STEP بگیر و بگو گزارش اعتبارسنجی چه می‌گوید، از جمله هر چیزی که بررسی نشده است.

</div>

## Run it
From the repository root (the STEP file and the report go to `build-out/`):

```bash
python examples/step_report.py                    # or: python examples/step_report.py 03-pipe-flange
```
Scripts: [`step_report.py`](../step_report.py), [`step-report.ts`](../../typescript/examples/step-report.ts).
