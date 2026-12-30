# Marine Cargo Risk Report in Power BI

Which cargo-ship accidents turn serious, and which months were abnormal? A Power BI version of the [marine cargo risk dashboard](https://chayanonboo.github.io/Chayanon_Boonthanom_Portfolio/dashboards/#marine), on 1,619 events reported to the UK Marine Accident Investigation Branch (MAIB), 2013–2021.

## Open it

**[Download MarineCargoRisk.pbix](https://github.com/Chayanonboo/code-for-articles/raw/main/code_PowerBI/marine-cargo-risk/MarineCargoRisk.pbix)** and open it in [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (Windows, free). The data is already inside.

GitHub cannot show a Power BI report in the browser. Without Power BI Desktop, see the screenshots on this page.

<details>
<summary>Open the project files instead</summary>

`MarineCargoRisk.pbip` holds the same report as readable text files. It needs the folders next to it, so it does not open when downloaded alone.

1. Download this repository (Code > Download ZIP) and unzip it.
2. Open `code_PowerBI/marine-cargo-risk/MarineCargoRisk.pbip` in Power BI Desktop.
3. Select **Refresh**; the charts are blank until then. If asked how to connect, choose **Anonymous**.

</details>

![Overview page in Power BI Desktop](screenshots/overview.jpg)

## Pages

| Page | Question it answers |
|---|---|
| Overview | Which months broke the control limit, and which ship types have the highest serious rate? |
| Risk matrix | Which accident types are frequent, which are severe, and which are both? |
| Ports and conditions | Where do events happen, and which conditions go with serious outcomes? |
| Data checks | Do 12 DAX figures match the ones published from the Python version? |

| | |
|---|---|
| ![Risk matrix](screenshots/risk-matrix.jpg) | ![Ports and conditions](screenshots/ports-and-conditions.jpg) |

All 12 figures matched when the report was refreshed in Power BI Desktop on 30 December 2026 ([screenshot](screenshots/data-checks.jpg)).

## Model

Star schema: one fact table and five dimensions.

| Table | Rows | Role |
|---|---|---|
| Events | One per cargo ship per accident | Fact |
| Date, Ship Type, Accident Type, Light, Severity | One per value | Dimensions; Severity carries the risk weight |
| Risk Factor | 6 | Odds ratios from Python, not linked to the filters |
| Data Check | 12 | Published figures to compare against |

DAX worth a look, all in [Events.tmdl](MarineCargoRisk.SemanticModel/definition/tables/Events.tmdl):

- **Control Limit**: mean + 2 standard deviations of the previous 24 months. It ignores the year filter when it looks back, so January 2020 still uses 2018 and 2019.
- **Risk Score**: events per year times the average severity weight.
- **Latest Year Change**: compares with the year before even when that year is filtered out.
- **Top 5 Port Share**: `TOPN` over named ports only.

## Test

```bash
python tests/check_figures.py    # needs pandas
```

Recalculates the 12 expected figures from the CSV. The Data checks page then compares them with the DAX results inside Power BI.

## Limits

- Counts, not rates per voyage: the data has no port calls or fleet size.
- Only 67 events were serious, so rates for small groups swing a lot.
- Light and sea state are often missing. They are shown as "Not recorded", never counted as daylight or calm sea.
- The logistic regression runs in [Python](../../code_Python/marine-cargo-risk); Power BI only shows its result.

Data: UK MAIB, Open Government Licence v3.0, through [Maritime-Risk](https://github.com/Jannda/Maritime-Risk).
