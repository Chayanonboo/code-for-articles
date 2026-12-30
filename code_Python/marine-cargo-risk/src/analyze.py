"""Step 2: cargo-ship risk analysis -> KPIs, risk matrix, risk-factor model, charts."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from style import AQUA, BLUE, GRAY, INK, INK2, RED, finish, plt

ROOT = Path(__file__).resolve().parents[1]
PROC, OUT = ROOT / "data/processed", ROOT / "outputs"
CH = OUT / "charts"
SEV_W = {"Marine incident": 1, "Less serious": 2, "Serious": 5, "Very serious": 10}
TANKERS = {"Chemical tanker", "Oil tanker", "Liquified gas tanker", "Tanker (liquid non-flammable)", "Combination carrier"}


def ship_group(t):
    if t in TANKERS:
        return "Tanker"
    return {"General cargo": "General cargo", "Container ship": "Container ship",
            "Ro-ro cargo": "Ro-Ro cargo", "Bulk carrier": "Bulk carrier"}.get(t, "Other cargo")


def load_cargo():
    ve = pd.read_csv(PROC / "vessel_events.csv", parse_dates=["date"])
    c = ve[ve.is_cargo == 1].copy()
    c["ship_group"] = c["ship_l3"].map(ship_group)
    c["event"] = c["event"].replace({"Grounding -> power": "Grounding / stranding"})
    minor = c["event"].value_counts()
    c.loc[c["event"].map(minor) < 10, "event"] = "Other (rare)"
    c["sev_w"] = c["severity"].map(SEV_W).fillna(1)
    return c


def risk_matrix(c, years):
    g = c.groupby("event").agg(events=("occ_id", "size"), serious_plus=("serious_plus", "sum"),
                               sev_w=("sev_w", "mean"), lives_lost=("lives_lost", "sum"))
    g["per_year"] = g["events"] / years
    g["serious_rate"] = g["serious_plus"] / g["events"]
    g["risk_score"] = g["per_year"] * g["sev_w"]  # frequency x mean severity weight
    g["risk_score_idx"] = 100 * g["risk_score"] / g["risk_score"].max()
    return g.sort_values("risk_score", ascending=False)


def model(c):
    m = c.copy()
    m["night"] = m["light"].isin(["Night", "Twilight"]).astype(int)
    m["rough_sea"] = (m["sea_force"] >= 4).astype(int)  # Douglas 4+ = moderate (1.25 m) or worse
    # Light and sea state are often not recorded. Give those rows their own flag, so that
    # night is compared with known daylight and rough sea with known calmer sea.
    m["light_unknown"] = (~m["light"].isin(["Night", "Twilight", "Daylight"])).astype(int)
    m["sea_unknown"] = m["sea_force"].isna().astype(int)
    m["old_vessel"] = (m["vessel_age"] >= 20).astype(int)
    m["large_vessel"] = (m["gt"] >= 10000).astype(int)
    m["foreign_flag"] = m["flag"].eq("Non-UK").astype(int)
    m["occupational"] = m["event"].eq("Occupational accident").astype(int)
    m = m.dropna(subset=["vessel_age", "gt"])
    f = "serious_plus ~ night + light_unknown + rough_sea + sea_unknown + old_vessel + large_vessel + foreign_flag + occupational"
    res = smf.logit(f, data=m).fit(disp=0)
    ci = np.exp(res.conf_int())
    tab = pd.DataFrame({"odds_ratio": np.exp(res.params), "ci_low": ci[0], "ci_high": ci[1], "p_value": res.pvalues}).drop("Intercept")
    return tab, res, len(m), int(m.serious_plus.sum())


def charts(c, monthly, rm, ships, ports, orr, n_model):
    # 1 monthly trend
    fig, ax = plt.subplots(figsize=(9, 3.6))
    x = pd.PeriodIndex(monthly.index, freq="M").to_timestamp()
    ax.plot(x, monthly["events"], color=BLUE, lw=1.5, label="Cargo-ship events / month")
    ax.plot(x, monthly["roll12"], color=INK, lw=2, label="12-month average")
    hi = monthly["flag"]
    ax.scatter(x[hi], monthly.loc[hi, "events"], s=40, color=RED, zorder=3, edgecolor="white", lw=1.5, label="Above control limit")
    ax.set_title("Cargo-ship accidents per month, UK waters"); ax.set_ylabel("events")
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    finish(fig, CH / "01_monthly_trend.png")

    # 2 risk matrix
    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.scatter(rm["per_year"], rm["serious_rate"] * 100, s=40 + rm["risk_score_idx"] * 4, color=BLUE, alpha=.85, edgecolor="white", lw=2)
    for ev, r in rm.iterrows():
        ax.annotate(ev, (r.per_year, r.serious_rate * 100), xytext=(8, 4), textcoords="offset points", fontsize=8.5, color=INK)
    ax.axvline(rm["per_year"].median(), color=GRAY, lw=1, ls="--"); ax.axhline(c.serious_plus.mean() * 100, color=GRAY, lw=1, ls="--")
    ax.set_xlabel("Frequency (events per year)"); ax.set_ylabel("% Serious / Very serious")
    ax.set_title("Risk matrix by event type (bubble = risk score)")
    finish(fig, CH / "02_risk_matrix.png")

    # 3 ship type
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    s = ships.sort_values("serious_rate")
    ax.barh(s.index, s["serious_rate"] * 100, color=BLUE, height=.6)
    for i, (k, r) in enumerate(s.iterrows()):
        ax.text(r.serious_rate * 100 + .2, i, f"{r.serious_rate:.1%}  (n={int(r.events)})", va="center", fontsize=8.5, color=INK2)
    ax.set_xlabel("% of events rated Serious / Very serious"); ax.set_title("Severity rate by cargo-ship type"); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, s["serious_rate"].max() * 100 * 1.45)
    finish(fig, CH / "03_ship_type_severity.png")

    # 4 ports
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    p = ports.iloc[::-1]
    ax.barh(p.index, p.values, color=BLUE, height=.6)
    for i, v in enumerate(p.values):
        ax.text(v + 1, i, str(v), va="center", fontsize=8.5, color=INK2)
    ax.set_title("Top 10 ports by cargo-ship events, 2013-2021"); ax.set_xlabel("events"); ax.grid(axis="y", visible=False)
    finish(fig, CH / "04_top_ports.png")

    # 5 odds ratios
    labels = {"night": "Night / twilight", "rough_sea": "Sea state 4+ (>=1.25 m)", "old_vessel": "Vessel age 20+ yrs",
              "large_vessel": "Large vessel (>=10,000 GT)", "foreign_flag": "Non-UK flag", "occupational": "Occupational (crew) accident"}
    o = orr.drop(["light_unknown", "sea_unknown"]).rename(index=labels).sort_values("odds_ratio")
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    y = range(len(o))
    sig = o["p_value"] < .05
    ax.hlines(y, o.ci_low, o.ci_high, color=GRAY, lw=2)
    ax.scatter(o.odds_ratio, y, s=50, color=[RED if v else BLUE for v in sig], zorder=3, edgecolor="white", lw=1.5)
    ax.set_yticks(list(y), o.index); ax.axvline(1, color=INK, lw=1); ax.set_xscale("log")
    from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter
    ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 4, 6])); ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}x"))
    ax.set_xlabel("Odds ratio of a Serious / Very serious outcome (log scale, 95% CI)")
    ax.set_title("Which factors make a cargo accident more severe?", loc="left", x=-0.45); ax.grid(axis="y", visible=False)
    finish(fig, CH / "05_risk_factors.png", "Red dot = significant at p<0.05 · grey line = 95% CI · logistic regression, n=" + f"{n_model:,}" + " cargo events · Source: UK MAIB 2013-2021")


def monthly_series(c):
    idx = pd.period_range(c["date"].min(), c["date"].max(), freq="M").astype(str)
    m = c.groupby("month").agg(events=("occ_id", "size"), serious_plus=("serious_plus", "sum")).reindex(idx, fill_value=0)
    m["roll12"] = m["events"].rolling(12, min_periods=6).mean()
    base = m["events"].shift(1).rolling(24, min_periods=12)
    m["ucl"] = base.mean() + 2 * base.std()  # control limit from the previous 24 months
    m["flag"] = m["events"] > m["ucl"]
    return m


def main():
    CH.mkdir(parents=True, exist_ok=True)
    c = load_cargo()
    years = c["year"].nunique()
    monthly = monthly_series(c)
    rm = risk_matrix(c, years)
    ships = c.groupby("ship_group").agg(events=("occ_id", "size"), serious_plus=("serious_plus", "sum"))
    ships["serious_rate"] = ships.serious_plus / ships.events
    ports = c[~c["port"].isin(["Other", "Unknown"])]["port"].value_counts().head(10)
    orr, res, n_model, pos_model = model(c)
    charts(c, monthly, rm, ships, ports, orr, n_model)

    yearly = c.groupby("year").size()
    k = {
        "period": f"{c.date.min():%Y-%m} to {c.date.max():%Y-%m}",
        "cargo_vessel_events": int(len(c)),
        "distinct_occurrences": int(c.occ_id.nunique()),
        "avg_events_per_month": round(monthly.events.mean(), 1),
        "serious_plus_events": int(c.serious_plus.sum()),
        "serious_plus_rate": round(c.serious_plus.mean(), 4),
        "very_serious_events": int((c.severity == "Very serious").sum()),
        "lives_lost": int(c.lives_lost.sum()),
        "vessels_sank": int(c.sank.eq("Yes").sum()),
        "non_uk_flag_share": round(c.flag.eq("Non-UK").mean(), 4),
        "top_event_by_frequency": rm.events.idxmax(),
        "top_event_share": round(rm.events.max() / len(c), 4),
        "top_event_by_risk_score": rm.index[0],
        "highest_severity_event": rm[rm.events >= 30].serious_rate.idxmax(),
        "highest_severity_event_rate": round(rm[rm.events >= 30].serious_rate.max(), 4),
        "highest_severity_ship_type": ships.serious_rate.idxmax(),
        "highest_severity_ship_rate": round(ships.serious_rate.max(), 4),
        "top_port": ports.index[0], "top_port_events": int(ports.iloc[0]),
        "top5_ports_share": round(ports.head(5).sum() / len(c), 4),
        "events_2021_vs_2020_pct": round(yearly[2021] / yearly[2020] - 1, 4),
        "months_above_control_limit": monthly.index[monthly.flag].tolist(),
        "model_n": n_model, "model_serious_cases": pos_model,
        "model_pseudo_r2": round(res.prsquared, 3),
    }
    (OUT / "kpis.json").write_text(json.dumps(k, indent=2))
    rm.round(4).to_csv(OUT / "risk_matrix_by_event.csv")
    ships.round(4).to_csv(OUT / "severity_by_ship_type.csv")
    orr.round(4).to_csv(OUT / "risk_factor_odds_ratios.csv")
    monthly.to_csv(OUT / "monthly_series.csv")
    yearly.rename("events").to_csv(OUT / "yearly_events.csv")
    print(json.dumps(k, indent=2)); print(rm.round(3).to_string()); print(ships.round(3)); print(orr.round(3)); print(yearly)


if __name__ == "__main__":
    main()
