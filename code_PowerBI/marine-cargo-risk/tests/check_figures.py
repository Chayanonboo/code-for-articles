"""Recalculate every figure on the "Data checks" page from the CSV, without Power BI.

Follows the same steps as the Power Query and DAX in the model, then compares the
result with the expected values stored in 'Data Check.tmdl'. It does not run DAX:
the report page does that when it is opened in Power BI Desktop.

Run from anywhere:  python tests/check_figures.py
"""
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
CSV = HERE.parents[1] / "code_Python/marine-cargo-risk/data/processed/vessel_events.csv"
TMDL = HERE / "MarineCargoRisk.SemanticModel/definition/tables/Data Check.tmdl"
WEIGHT = {"Marine incident": 1, "Less serious": 2, "Serious": 5, "Very serious": 10}


def control_limit_breaches(events):
    months = pd.period_range("2013-01", "2021-12", freq="M").astype(str)
    counts = events.groupby("month").size().reindex(months, fill_value=0).tolist()
    breaches = 0
    for i, n in enumerate(counts):
        prior = pd.Series(counts[max(0, i - 24):i])
        if len(prior) >= 12 and n > prior.mean() + 2 * prior.std():
            breaches += 1
    return breaches


def main():
    df = pd.read_csv(CSV)
    c = df[df.is_cargo == 1]
    serious = c.severity.isin(["Serious", "Very serious"])
    roro, contact = c.ship_l3 == "Ro-ro cargo", c.event == "Contact"
    by_year = c.groupby("year").size()
    ports = c.port[~c.port.isin(["Other", "Unknown"])].value_counts()
    actual = {
        "Cargo-ship events": len(c),
        "Distinct accidents": c.occ_id.nunique(),
        "Serious or very serious events": serious.sum(),
        "Serious rate, %": 100 * serious.mean(),
        "Serious rate, Ro-Ro cargo, %": 100 * serious[roro].mean(),
        "Serious rate, contact on Ro-Ro, %": 100 * serious[roro & contact].mean(),
        "Risk score, contact": contact.sum() / 9 * c.severity[contact].map(WEIGHT).mean(),
        "Months above the control limit": control_limit_breaches(c),
        "2021 against 2020, %": 100 * (by_year[2021] / by_year[2020] - 1),
        "Events in Liverpool": ports["Liverpool"],
        "Top five ports, % of events": 100 * ports.head(5).sum() / len(c),
        "Lives lost": c.lives_lost.sum(),
    }
    expected = {name: float(v) for name, v in re.findall(r'\{\d+, "([^"]+)", ([\d.]+)\}', TMDL.read_text(encoding="utf-8"))}
    assert expected.keys() == actual.keys(), expected.keys() ^ actual.keys()
    failed = 0
    for name, want in expected.items():
        ok = abs(round(float(actual[name]), 1) - want) < 0.05
        failed += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {float(actual[name]):,.1f} (expected {want:,.1f})")
    raise SystemExit(f"{failed} figure(s) differ" if failed else 0)


if __name__ == "__main__":
    main()
