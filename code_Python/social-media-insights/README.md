# Social Media Insights: Airline Tweet Sentiment

Personal project built only from public data.

**Dataset:** [Twitter US Airline Sentiment](https://www.kaggle.com/datasets/crowdflower/twitter-airline-sentiment) (Kaggle / CrowdFlower "Data for Everyone", CC BY-NC-SA 4.0).
14,640 tweets that mention 6 US airlines, Feb 16–24 2015, with a human-labeled sentiment, a complaint reason and a retweet count.
All numbers below are real results from this dataset (no mock values).

## Files
| File | What it is | Use in Looker Studio |
|---|---|---|
| `tweets_clean.csv` (not in this repo; created by `analysis.py`) | 14,485 tweets after de-duplication, one row per tweet, with date/hour, airline, sentiment (human + model), complaint reason, retweets, text features | Main data source |
| `daily_airline_summary.csv` | Tweets and sentiment counts per day per airline, net sentiment | Time-series chart |
| `airline_scorecard.csv` | Per airline: tweets, % negative, % positive, Net Sentiment Score, retweet rate | Scorecard table |
| `complaint_drivers.csv` | Negative tweets per airline per complaint reason | Driver bar / heatmap |
| `hourly_volume.csv` | Tweets and % negative by hour (PST) | Hour-of-day chart |
| `kpis.json` | Every KPI and model metric used below | Reference |
| `charts/*.png` | 5 static charts for the portfolio page | Portfolio images |
| `analysis.py`, `charts.py` | Reproducible code: `python analysis.py Tweets.csv out/` then `python charts.py out/` | GitHub repo |

## Run
Download `Tweets.csv` from the Kaggle page above. Tweet text is not redistributed here.
```bash
pip install pandas numpy scikit-learn matplotlib vaderSentiment
mkdir -p out/charts
python analysis.py Tweets.csv out
python charts.py out
```

## Headline KPIs
| KPI | Value |
|---|---|
| Tweets analysed | **14,485** (from 14,640; 155 duplicates removed) |
| Brands tracked | **6** airlines, 8 days |
| Negative share | **62.7%** (neutral 21.2%, positive 16.1%) |
| Net Sentiment Score (positive − negative) | **−46.6** |
| Best / worst brand NSS | Virgin America **−6** / US Airways **−68** |
| Top complaint driver | **Customer Service Issue, 36.5%** of negatives with a known reason; Late Flight 20.9% (together 57%) |
| Engagement: retweet rate negative vs positive | **6.6% vs 3.3% → negative tweets are retweeted 2.0× more** (chi-square p < 0.001) |
| Tweets with a link / hashtag | retweeted **1.9×** (9.5% vs 4.9%) / **1.9×** (8.6% vs 4.6%) as often |
| Sentiment model accuracy (held-out 20%, n = 2,897) | **80.5%** (macro F1 0.76; negative-class F1 0.88) vs VADER 54.6% and 62.7% majority baseline |
| Peak hour | **9 AM PST** (952 tweets) |

## Problem / Method / Result

**Problem.** A brand's social team sees thousands of mentions a week but cannot tell which brands are losing the conversation, why customers are angry, or which posts will spread. Reading every comment by hand doesn't scale.

**Method.**
1. Took a public Kaggle dataset of 14,640 airline tweets; cleaned it in Python (pandas): removed 155 duplicates, parsed timestamps, extracted hour/day, mentions, hashtags and links.
2. Built a sentiment classifier (TF-IDF word + character n-grams, logistic regression) and tested it on a held-out 20% against an off-the-shelf lexicon model (VADER).
3. Measured engagement as retweet rate and compared it across sentiment, brand and post features (chi-square test).
4. Exported tidy tables and wrote a Looker Studio dashboard spec (below): KPI tiles, brand scorecard, sentiment trend, complaint drivers, hour-of-day.

**Result.**
- 62.7% of brand mentions were negative (Net Sentiment −46.6). Sentiment ranged from Virgin America (−6) to US Airways (−68).
- Customer service, not flight delays, was the #1 complaint (36.5% vs 20.9%), so the fix is response handling, not operations alone.
- Negative tweets were retweeted 2× more often than positive ones (p < 0.001): complaints spread, so they need a fast reply.
- The custom model reached 80.5% accuracy, 26 points above VADER, so new mentions can be auto-tagged and routed without manual reading.

## ภาษาไทย (สำหรับหน้า portfolio)

**Problem.** ทีมโซเชียลของแบรนด์ได้รับ mention หลายพันข้อความต่อสัปดาห์ แต่ไม่รู้ว่าแบรนด์ไหนกำลังเสียภาพลักษณ์ ลูกค้าไม่พอใจเรื่องอะไร และโพสต์แบบไหนจะถูกแชร์ต่อ การอ่านทีละข้อความไม่ทันกับปริมาณ

**Method.** ใช้ dataset สาธารณะจาก Kaggle (ทวีตถึงสายการบิน 14,640 ข้อความ) ทำความสะอาดข้อมูลด้วย Python ตัดข้อมูลซ้ำ 155 แถว สร้างโมเดลจำแนก sentiment (TF-IDF + Logistic Regression) แล้วทดสอบกับข้อมูล 20% ที่กันไว้เทียบกับ VADER วัด engagement จากอัตราการรีทวีตและทดสอบทางสถิติ (chi-square) จากนั้นส่งออกตารางและออกแบบ spec สำหรับ dashboard ใน Looker Studio

**Result.** mention 62.7% เป็นเชิงลบ (Net Sentiment −46.6) ปัญหาอันดับ 1 คือบริการลูกค้า (36.5%) มากกว่าเที่ยวบินล่าช้า (20.9%) ทวีตเชิงลบถูกรีทวีตมากกว่าเชิงบวก 2 เท่า (p < 0.001) และโมเดลแม่นยำ 80.5% สูงกว่า VADER 26 จุด ใช้ติดแท็กและส่งต่อ mention ใหม่อัตโนมัติได้

## Looker Studio dashboard spec
Data sources: upload `tweets_clean.csv` (main), `daily_airline_summary.csv`, `complaint_drivers.csv` via *Add data → File upload* (or load them into Google Sheets / BigQuery first).

Calculated fields on `tweets_clean`:
- `Negative %` = `SUM(CASE WHEN airline_sentiment = "negative" THEN 1 ELSE 0 END) / COUNT(tweet_id)`
- `Positive %` = same with `"positive"`
- `Net Sentiment Score` = `(Positive % − Negative %) * 100`
- `Retweet rate` = `SUM(CASE WHEN retweeted THEN 1 ELSE 0 END) / COUNT(tweet_id)`

Page layout (one page, 1200 px wide):
1. **Filter row:** date range (`created_pst`), airline (dropdown), sentiment (dropdown).
2. **KPI tiles:** Tweets, Negative %, Net Sentiment Score, Retweet rate, Model accuracy (static text 80.5%).
3. **Brand scorecard:** 100% stacked bar, dimension `airline`, metric record count, breakdown `airline_sentiment` (colors: negative #ec4647, neutral #bdbdbd, positive #257de0), sorted by Net Sentiment Score.
4. **Sentiment trend:** stacked column, dimension `date`, breakdown `airline_sentiment`.
5. **Complaint drivers:** bar chart from `complaint_drivers`, dimension `negativereason`, metric `tweets`, excluding "Can't Tell"; airline filter applies.
6. **Engagement:** bar chart `Retweet rate` by `airline_sentiment`; second bar by `has_url`.
7. **Hour of day:** column chart `hour` vs record count, with `Negative %` as tooltip.
8. **Tweet explorer:** table with `created_pst`, `airline`, `airline_sentiment`, `model_sentiment`, `negativereason`, `retweet_count`, `text`, sorted by retweets.

## Caveats (worth stating on the portfolio page)
- American Airlines tweets in this dataset only start on Feb 22 2015, which is why daily volume roughly doubles on Feb 22–23. Compare brands by share (%), not raw counts, across days.
- Feb 16 (4 tweets) and Feb 24 (partial day) are incomplete.
- Retweets are the only engagement field; most tweets have 0 (5.3% were retweeted at least once).
- Sentiment labels come from crowd workers; the model was trained on 80% and scored on the other 20%. The `model_sentiment` column on training rows (`split = train`) is in-sample.
