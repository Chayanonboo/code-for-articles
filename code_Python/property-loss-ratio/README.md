# Property Insurance Loss Ratio Analysis & Risk Segmentation

Python project ที่วิเคราะห์ loss ratio ประกันภัยทรัพย์สินตามประเภททรัพย์และพื้นที่ แล้วสร้างโมเดลแยกกลุ่มความเสี่ยงระดับกรมธรรม์ ใช้ข้อมูลสาธารณะทั้งหมด

## KPI (ผลจริงจากการรัน `src/analysis.py`)

| KPI | ค่า |
|---|---|
| Overall property loss ratio (FY2005–2010, 7 รัฐ) | **65.0%** (เคลม AUD 26.4bn / เบี้ย AUD 40.7bn) |
| Loss ratio: Home (Houseowners) / Commercial (Fire & ISR) | **67.7% / 61.2%** |
| จุดที่ขาดทุนสูงสุด | **QLD Commercial 114%** (ถ้าไม่รวม FY2008 เหลือ 63%) |
| ปีที่แย่ที่สุด | **Commercial FY2008 110%**, Home FY2009 85% |
| Model test AUC (Logistic regression) | **0.70** (5-fold CV 0.72 ± 0.02) |
| High-risk tier vs Low-risk tier claim rate | **49% vs 13% (3.9 เท่า)** |
| High tier: 18% ของกรมธรรม์ จับเคลมได้ | **40% ของเคลมทั้งหมด** |

## Problem
ประกันภัยทรัพย์สินมีผลกำไรต่างกันมากตามประเภททรัพย์และพื้นที่ และภัยธรรมชาติปีเดียวก็ทำให้ทั้งพอร์ตขาดทุนได้ ฝ่าย underwriting ต้องรู้ว่าส่วนไหนของพอร์ตกินกำไร และต้องคัดแยกกรมธรรม์ความเสี่ยงสูงตั้งแต่ตอนรับประกัน

## Method
1. **Loss ratio analysis:** ใช้สถิติ APRA ราย half-year (เบี้ยรับรวมและค่าสินไหมที่เกิดขึ้นรวม) ของ Houseowners/householders กับ Fire & ISR ใน 7 รัฐของออสเตรเลีย เก็บเฉพาะยอดสิ้นปีงบเดือนมิถุนายน (6 ปีที่ไม่ทับกัน) แล้วคำนวณ loss ratio ตามประเภททรัพย์ × รัฐ × ปี และดูความผันผวนรายปี
2. **Risk segmentation model:** ใช้ข้อมูลกรมธรรม์อาคาร 7,160 รายการ สร้าง feature (ขนาดอาคาร, ประเภท, อายุอาคาร, จำนวนหน้าต่าง, เมือง/ชนบท, ใช้อยู่อาศัยหรือไม่, รั้ว/สวน/ทาสี, ระยะเวลาคุ้มครอง, geo zone แบบ target encoding) เทียบ Logistic regression กับ Gradient boosting ด้วย 5-fold CV แล้วตั้งเกณฑ์ Low/Medium/High (40/40/20%) จาก training set และวัดผลบน test set ที่ไม่เคยใช้ฝึก
3. **Explainability:** ใช้ permutation importance และโปรไฟล์ของแต่ละ tier

## Result
- Loss ratio รวม 65% แต่ **ต่างกันมากตามพื้นที่**: QLD 90% กับ NT 44% และ NSW+ACT 54%
- **ความเสี่ยงกระจุกในปีภัยพิบัติ**: Commercial QLD ปี FY2008 มี loss ratio 382% ทำให้ผล 6 ปีของ QLD Commercial เป็น 114% ส่วน Home VIC ขึ้นไป 109% ใน FY2009 ซึ่งตรงกับปีที่เกิดไฟป่า Black Saturday (ก.พ. 2009) จึงควรดูแลด้าน cat exposure และ reinsurance ตามรัฐ ไม่ใช่ดูแค่ค่าเฉลี่ย
- **ขนาดอาคารเป็นตัวแปรที่สำคัญที่สุด**: อาคาร quintile ใหญ่สุดเคลม 46% เทียบกับ 10% ในกลุ่มเล็กสุด และ Building Type 4 เคลม 34% เทียบกับ Type 1 ที่ 18%
- **โมเดลแยกกลุ่มได้จริง**: High tier เคลม 49% เทียบกับ Low tier 13% (3.9 เท่า) และ 18% ของกรมธรรม์ (High tier) ครอบคลุม 40% ของเคลม ใช้เป็นเกณฑ์ส่งตรวจ survey หรือปรับเบี้ยได้

![Loss ratio heatmap](figures/A1_loss_ratio_heatmap.png)
![Loss ratio trend](figures/A2_loss_ratio_trend.png)
![Loss ratio by state](figures/A3_loss_ratio_by_state.png)
![Claim drivers](figures/B1_claim_frequency_drivers.png)
![Risk tiers](figures/B2_risk_tiers.png)
![Feature importance](figures/B3_feature_importance.png)

## Data sources
- **APRA Half-Yearly General Insurance Bulletin** (Tables 10–11: GWP and gross incurred claims by state) ผ่าน R package [CASdatasets](https://github.com/dutangc/CASdatasets) (`ausNLHYPremByState`, `ausNLHYClaimByState`) หน่วยเป็นล้าน AUD
- **Building Insurance Claim dataset**: Data Science Nigeria "Insurance Prediction" challenge (Zindi) ซึ่งมีบน Kaggle ด้วย ไฟล์ `train_data.csv` (7,160 rows) นำมาจาก mirror บน GitHub

## Limitations
- ข้อมูล APRA เป็นระดับตลาด ไม่มี exposure; loss ratio ใช้ written premium และ gross claims ก่อน reinsurance
- ข้อมูลอาคารไม่มีเบี้ยและยอดเคลม ส่วน B จึงทำนาย **ความถี่การเคลม** ไม่ใช่ loss ratio และ Building_Type 1–4 เป็นรหัสที่ถูกปกปิด
- ข้อมูล 2 ชุดมาจากคนละตลาด: ส่วน A บอกว่าพอร์ตขาดทุนที่ไหน ส่วน B แสดงวิธีคัดกรองความเสี่ยงตอนรับประกัน

## Run
ไฟล์กรมธรรม์อาคารไม่ได้แนบใน repo นี้ ให้ดาวน์โหลด `train_data.csv` (Data Science Nigeria "Insurance Prediction") จาก Zindi หรือ Kaggle แล้วบันทึกเป็น `data/building_claims.csv` ก่อนรัน

```bash
pip install -r requirements.txt
python src/analysis.py                 # figures/ + outputs/results.json
jupyter notebook notebooks/property_loss_ratio.ipynb
```
