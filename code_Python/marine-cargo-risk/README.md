# Marine Cargo Risk Dashboard

Risk analysis of cargo-ship accidents in UK waters, plus a monthly report that is generated automatically.
Built only from public data: the UK Marine Accident Investigation Branch (MAIB) occurrence database, 2013–2021.

**[Open the interactive dashboard](https://chayanonboo.github.io/Chayanon_Boonthanom_Portfolio/dashboards/#marine)**. It is one HTML page with JavaScript charts ([source](https://github.com/Chayanonboo/Chayanon_Boonthanom_Portfolio/blob/main/docs/dashboards/index.html)). The scripts here clean the data behind it.

[![Dashboard](dashboard/cargo-dashboard-overview.png)](https://chayanonboo.github.io/Chayanon_Boonthanom_Portfolio/dashboards/#marine)

## Problem / Method / Result (ภาษาไทย)

**Problem**
ทีม marine cargo underwriting ต้องตอบให้ได้ว่าอุบัติเหตุแบบไหน เรือประเภทไหน และสภาพแวดล้อมแบบไหนที่ทำให้ความเสียหายรุนแรง แต่ข้อมูลอุบัติเหตุทางทะเลมักกระจัดกระจาย การสรุปรายเดือนยังทำมือ และไม่มีเกณฑ์ชัดว่าเดือนไหนผิดปกติจนต้องตรวจสอบ

**Method**
- ใช้ฐานข้อมูลอุบัติเหตุสาธารณะของ UK MAIB ปี 2013–2021 (4,488 แถว) คัดเฉพาะเรือสินค้า (general cargo, container, Ro-Ro cargo, bulk, tanker)
- Python (pandas) ทำความสะอาดข้อมูล: แปลงวันที่จาก Excel serial, รวมชื่อหมวดที่สะกดต่างกัน, ตัดแถวซ้ำที่เกิดจากผู้บาดเจ็บหลายคน ได้ 1,619 เหตุการณ์ระดับเรือ
- Risk matrix: ความถี่ต่อปี × น้ำหนักความรุนแรง (Marine incident 1, Less serious 2, Serious 5, Very serious 10)
- Logistic regression (statsmodels) หาปัจจัยที่สัมพันธ์กับโอกาสเกิดเหตุรุนแรง (Serious / Very serious) โดยแยกแถวที่ไม่ได้บันทึกสภาพแสงหรือคลื่นเป็นกลุ่ม "ไม่ทราบ"
- รายงานรายเดือนอัตโนมัติ: สคริปต์ Python สร้างรายงาน HTML พร้อม KPI, กราฟ 24 เดือน และ control limit (ค่าเฉลี่ย 24 เดือนก่อนหน้า + 2 SD) เพื่อแจ้งเตือนเดือนที่ผิดปกติ มีไฟล์ตัวอย่าง GitHub Actions สำหรับตั้งให้รันทุกวันที่ 1 ของเดือน

**Result**
- เรือ Ro-Ro cargo มีสัดส่วนเหตุรุนแรง 11.1% สูงกว่าค่าเฉลี่ยเรือสินค้า (4.1%) ประมาณ 2.7 เท่า
- อุบัติเหตุตอนกลางคืน/โพล้เพล้ มี odds ที่จะรุนแรงเป็น 2.5 เท่าของตอนกลางวัน (p = 0.004) ส่วนคลื่นระดับ 4 ขึ้นไป (≥1.25 ม.) ได้ 2.2 เท่า แต่ยังสรุปไม่ได้ชัด (p = 0.064) อายุเรือ ขนาดเรือ และธงเรือไม่มีผลอย่างมีนัยสำคัญ
- การชนท่า/วัตถุ (Contact) เกิดบ่อยที่สุด 30% ของเหตุการณ์ และมี risk score สูงสุด ส่วนไฟไหม้/ระเบิดเกิดน้อยแต่รุนแรง 11.9%
- 5 ท่าเรือแรกรวมกันคิดเป็น 42.5% ของเหตุการณ์ทั้งหมด (Liverpool สูงสุด 239 ครั้ง) จึงควรกำหนด rate/เงื่อนไขตามท่าเรือ
- ระบบ control limit จับเดือนผิดปกติได้ 8 เดือน โดย 3 เดือนอยู่ในปี 2021 ซึ่งมีเหตุการณ์เพิ่มขึ้น 62% จากปี 2020 ลดงานสรุปรายงานรายเดือนจากทำมือเหลือรันสคริปต์ครั้งเดียว

## Problem / Method / Result (English)

**Problem.** Marine cargo underwriters need to know which accident types, ship types and conditions drive severe losses, but accident data is scattered, monthly reporting is manual, and there is no rule for when a month is abnormal enough to investigate.

**Method.** Cleaned the public UK MAIB occurrence database (2013–2021) in pandas and kept cargo ships only (1,619 vessel-level events). Built a frequency × severity risk matrix, fitted a logistic regression for Serious / Very serious outcomes (events with no recorded light or sea state form their own "unknown" groups), and wrote a Python report generator that produces a monthly HTML report with KPIs and a statistical control limit (prior 24-month mean + 2 SD). A sample GitHub Actions workflow is included to schedule it for the 1st of each month.

**Result.** Ro-Ro cargo ships have an 11.1% severe-outcome rate, about 2.7× the cargo average of 4.1%. Night/twilight accidents have 2.5× the odds of a severe outcome (p = 0.004). Sea state 4+ points the same way (OR 2.2) but is not statistically clear (p = 0.064); vessel age, size and flag show no clear effect. Contact is the most frequent event (30%) and the top risk score. Five ports account for 42.5% of events. The control limit flagged 8 abnormal months, 3 of them in 2021, when events rose 62% over 2020.

## KPIs (real numbers, from `outputs/kpis.json`)

| KPI | Value |
|---|---|
| Cargo-ship events analysed (2013–2021) | 1,619 (1,571 distinct accidents) |
| Average events per month | 15.0 |
| Serious / Very serious rate | 4.1% (67 events, 11 very serious) |
| Lives lost on cargo ships | 7 |
| Most frequent event | Contact, 30.0% of events |
| Most severe event type (n ≥ 30) | Fire / explosion, 11.9% serious |
| Most severe ship type | Ro-Ro cargo, 11.1% serious (≈2.7× average) |
| Night / twilight effect | Odds ratio 2.47 (95% CI 1.33–4.57) |
| Sea state 4+ effect | Odds ratio 2.18 (95% CI 0.96–4.96), not significant at 5% |
| Occupational (crew) accident effect | Odds ratio 2.84 (95% CI 1.50–5.38) |
| Top port | Liverpool, 239 events |
| Top-5 port concentration | 42.5% of events |
| Non-UK flagged share | 87.0% |
| 2021 vs 2020 | +61.9% events |
| Months above control limit | 8 (2015-01, 2015-03, 2015-04, 2016-08, 2019-03, 2021-02, 2021-07, 2021-09) |

## Charts

| | |
|---|---|
| ![](outputs/charts/02_risk_matrix.png) | ![](outputs/charts/05_risk_factors.png) |
| ![](outputs/charts/03_ship_type_severity.png) | ![](outputs/charts/04_top_ports.png) |

Sample monthly reports: `reports/cargo_risk_report_2021-12.html` (normal month) and `reports/cargo_risk_report_2021-09.html` (flagged month).

## How to run

```bash
pip install -r requirements.txt
./run_all.sh                    # clean -> analyse -> report for the latest month
python src/monthly_report.py --month 2021-09
```

Project layout:

```
data/raw/maib_2013_2021.xlsx     source workbook (MAIB occurrence data)
src/clean.py                     cleaning, dedupe, standardised categories
src/analyze.py                   KPIs, risk matrix, logistic regression, charts
src/monthly_report.py            automated monthly HTML report
.github/workflows/monthly-report.yml   sample schedule; needs to sit at the root of its own repo to run
outputs/                         kpis.json, CSV tables, charts
reports/                         generated monthly reports
```

## Data source and limits

- Source: UK Marine Accident Investigation Branch (MAIB) occurrence database, published on gov.uk under the Open Government Licence v3.0. The 2013–2021 workbook used here was taken from a public research repository (github.com/Jannda/Maritime-Risk) that compiled it from the MAIB release. To extend past 2021, download the newer MAIB data release from gov.uk and replace the file in `data/raw/`.
- Counts are accidents reported to MAIB, not rates per voyage or per ship, because the data has no exposure (fleet size or port calls). The 2021 rise may partly reflect reporting changes.
- The regression explains only a small part of severity (pseudo R² 0.05). Treat the odds ratios as risk signals, not predictions.
- Light or sea state is missing for many events. Using only the 861 events with both recorded, night/twilight stays significant (OR 2.8), sea state 4+ does not (OR 2.1), and the crew-accident effect is weaker (OR 1.9, p = 0.15).
- Some records only give the month, so they are dated the 1st of that month.
