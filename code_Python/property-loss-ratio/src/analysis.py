"""Property Insurance Loss Ratio Analysis & Risk Segmentation.

Part A  - Loss ratio by property class and region (APRA half-yearly statistics,
          Houseowners/householders + Fire & ISR, 7 Australian states, FY2005-FY2010).
Part B  - Policy-level risk segmentation on the public Building Insurance Claim
          dataset (Kaggle / Zindi DSN "Insurance Prediction"), 7,160 policies.

Run:  python src/analysis.py   (from the project root)
Outputs: figures/*.png, outputs/*.csv, outputs/results.json
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyreadr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder

ROOT = Path(__file__).resolve().parents[1]
DATA, FIG, OUT = ROOT / "data", ROOT / "figures", ROOT / "outputs"
FIG.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
SEED = 42

# ---- chart style (validated default palette: blue / orange, recessive grid) ----
BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec",
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.titlecolor": INK, "figure.dpi": 150,
    "savefig.bbox": "tight", "legend.frameon": False,
})
PROPERTY = {"Houseowners/householders": "Home (Houseowners)", "Fire and ISR": "Commercial (Fire & ISR)"}


# =============================================================================
# Part A - Loss ratio by property class x state
# =============================================================================
def load_apra() -> pd.DataFrame:
    def long(name: str, value: str) -> pd.DataFrame:
        df = pyreadr.read_r(DATA / f"{name}.rda")[name]
        d = df.melt(id_vars="Class", var_name="k", value_name=value)
        d["State"] = d["k"].str.extract(r"^([A-Za-z]+)")[0]
        d["Period"] = d["k"].str.extract(r"(\d{6})$")[0]
        return d.drop(columns="k")

    m = long("ausNLHYPremByState", "GWP").merge(
        long("ausNLHYClaimByState", "GIC"), on=["Class", "State", "Period"])
    # APRA figures are rolling 12-month totals; keep June year-ends -> 6 non-overlapping FYs
    m = m[m["Period"].str.endswith("06")].copy()
    m["FY"] = m["Period"].str[:4].astype(int)
    m = m[m["Class"].isin(PROPERTY)].copy()
    m["Line"] = m["Class"].map(PROPERTY)
    m["State"] = m["State"].replace({"NSWACT": "NSW+ACT"})
    return m[["Line", "State", "FY", "GWP", "GIC"]]


def part_a(results: dict) -> pd.DataFrame:
    apra = load_apra()
    st = apra[apra.State != "Total"]
    apra.to_csv(OUT / "apra_property_long.csv", index=False)

    tot = st[["GWP", "GIC"]].sum()
    by_line = st.groupby("Line")[["GWP", "GIC"]].sum().assign(LR=lambda d: d.GIC / d.GWP)
    by_cell = st.groupby(["Line", "State"])[["GWP", "GIC"]].sum().assign(LR=lambda d: d.GIC / d.GWP)
    by_year = st.groupby(["Line", "FY"])[["GWP", "GIC"]].sum().assign(LR=lambda d: d.GIC / d.GWP)
    by_state = st.groupby("State")[["GWP", "GIC"]].sum().assign(LR=lambda d: d.GIC / d.GWP)
    by_cell.to_csv(OUT / "loss_ratio_line_state.csv")
    by_year.to_csv(OUT / "loss_ratio_line_year.csv")

    # state-year volatility (std of annual LR) for the 6 large states, both lines
    sy = st.groupby(["Line", "State", "FY"])[["GWP", "GIC"]].sum()
    sy["LR"] = sy.GIC / sy.GWP
    vol = sy.groupby(["Line", "State"])["LR"].agg(["std", "max"])

    worst = by_cell["LR"].idxmax()
    results["part_a"] = {
        "period": "FY2005-FY2010 (years ending June)",
        "gwp_aud_m": float(tot.GWP), "gic_aud_m": float(tot.GIC),
        "overall_loss_ratio": round(float(tot.GIC / tot.GWP), 4),
        "loss_ratio_by_line": by_line["LR"].round(4).to_dict(),
        "loss_ratio_by_state": by_state["LR"].round(4).to_dict(),
        "worst_cell": {"line": worst[0], "state": worst[1], "lr": round(float(by_cell.loc[worst, "LR"]), 4)},
        "cells_above_100pct": int((by_cell["LR"] > 1).sum()),
        "loss_ratio_by_line_year": {f"{k[0]}|{k[1]}": round(v, 4) for k, v in by_year["LR"].items()},
        "worst_line_year": {"key": "|".join(map(str, by_year["LR"].idxmax())), "lr": round(float(by_year["LR"].max()), 4)},
        "volatility_std_by_cell": vol["std"].round(4).rename(index=lambda x: x).to_dict(),
    }
    results["part_a"]["volatility_std_by_cell"] = {f"{a}|{b}": v for (a, b), v in vol["std"].round(4).items()}

    # --- Figure A1: loss ratio heatmap, line x state -----------------------------
    order = by_state.sort_values("GWP", ascending=False).index.tolist()
    piv = by_cell["LR"].unstack("State")[order]
    fig, ax = plt.subplots(figsize=(8.4, 2.6))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blues", ["#eaf2fc", "#7fb2ee", "#1c5fb0", "#0b2f5e"])
    im = ax.imshow(piv.values, cmap=cmap, vmin=0.4, vmax=1.15, aspect="auto")
    ax.set_xticks(range(len(order)), order)
    ax.set_yticks(range(len(piv)), piv.index)
    ax.grid(False)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=10,
                    color="white" if v > 0.75 else INK, fontweight="bold" if v > 1 else None)
    ax.set_title("Gross loss ratio by property line and state, FY2005-2010 (pooled)", loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02, format=matplotlib.ticker.PercentFormatter(1, 0))
    cb.outline.set_visible(False)
    fig.text(0.0, -0.06, "Loss ratio = gross incurred claims / gross written premium. States ordered by premium volume. Source: APRA via CASdatasets.",
             fontsize=8, color=INK2)
    fig.savefig(FIG / "A1_loss_ratio_heatmap.png")
    plt.close(fig)

    # --- Figure A2: loss ratio trend by line ------------------------------------
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for line, color in zip(PROPERTY.values(), [BLUE, ORANGE]):
        s = by_year.loc[line, "LR"]
        ax.plot(s.index, s.values, color=color, lw=2, marker="o", ms=6, label=line,
                markeredgecolor="white", markeredgewidth=1.5)
        ax.annotate(f"{s.iloc[-1]:.0%}", (s.index[-1], s.iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)
        peak = s.idxmax()
        ax.annotate(f"{s.max():.0%}", (peak, s.max()), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=9, color=INK, fontweight="bold")
    ax.axhline(1, color=GRAY, lw=1, ls="--")
    ax.text(2005, 1.01, "100% = claims equal premium", fontsize=8, color=INK2, va="bottom")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
    ax.set_ylim(0.3, 1.25)
    ax.set_xticks(by_year.loc[list(PROPERTY.values())[0]].index, [f"FY{y}" for y in range(2005, 2011)])
    ax.set_title("Property loss ratio by year (all states)", loc="left")
    ax.legend(loc="upper left", ncols=1, fontsize=9)
    fig.savefig(FIG / "A2_loss_ratio_trend.png")
    plt.close(fig)

    # --- Figure A3: premium share vs loss ratio by state (bar) -------------------
    bs = by_state.loc[order]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    bars = ax.bar(bs.index, bs.LR, color=BLUE, width=0.6)
    ax.bar_label(bars, labels=[f"{v:.0%}" for v in bs.LR], padding=3, fontsize=9, color=INK)
    ax.axhline(float(tot.GIC / tot.GWP), color=ORANGE, lw=2)
    ax.text(len(bs) - 0.6, float(tot.GIC / tot.GWP) + 0.06, f"National {tot.GIC / tot.GWP:.0%}",
            ha="right", fontsize=9, color=INK)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
    ax.set_ylim(0, 1.05)
    ax.set_title("Property loss ratio by state (home + commercial, FY2005-2010)", loc="left")
    fig.savefig(FIG / "A3_loss_ratio_by_state.png")
    plt.close(fig)
    return apra


# =============================================================================
# Part B - Policy-level risk segmentation
# =============================================================================
def load_buildings() -> pd.DataFrame:
    d = pd.read_csv(DATA / "building_claims.csv", dtype={"Geo_Code": str})
    d = d.rename(columns={"Building Dimension": "Building_Dimension"})
    d["Windows"] = pd.to_numeric(d["NumberOfWindows"].str.strip().replace({">=10": "10"}), errors="coerce")
    d["Building_Age"] = (d["YearOfObservation"] - d["Date_of_Occupancy"]).clip(lower=0)
    d["Log_Dimension"] = np.log1p(d["Building_Dimension"])
    # Geo_Code lost its leading zero for some rows (e.g. 6083 -> 06083); zone = first 2 chars
    g = d["Geo_Code"].str.zfill(5)
    d["Geo_Zone"] = g.str[:2]
    d["Building_Type"] = d["Building_Type"].astype(str)
    return d


NUM = ["Log_Dimension", "Building_Age", "Windows", "Insured_Period", "YearOfObservation"]
CAT = ["Building_Type", "Settlement", "Residential", "Building_Painted", "Building_Fenced", "Garden"]
GEO = ["Geo_Zone"]


def preprocessor(scale: bool) -> ColumnTransformer:
    num = [SimpleImputer(strategy="median", add_indicator=True)] + ([StandardScaler()] if scale else [])
    return ColumnTransformer([
        ("num", make_pipeline(*num), NUM),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore")), CAT),
        ("geo", make_pipeline(SimpleImputer(strategy="constant", fill_value="NA"),
                              TargetEncoder(target_type="binary", cv=StratifiedKFold(5, shuffle=True, random_state=SEED))), GEO),
    ])


def part_b(results: dict) -> None:
    d = load_buildings()
    X, y = d[NUM + CAT + GEO], d["Claim"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEED)

    models = {
        "Logistic regression": make_pipeline(preprocessor(True), LogisticRegression(max_iter=2000, C=0.5)),
        "Gradient boosting": make_pipeline(preprocessor(False), HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=300, max_leaf_nodes=15, min_samples_leaf=40,
            l2_regularization=1.0, early_stopping=True, random_state=SEED)),
    }
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    perf = {}
    for name, m in models.items():
        cv_auc = cross_val_score(m, X_tr, y_tr, cv=cv, scoring="roc_auc")
        m.fit(X_tr, y_tr)
        perf[name] = {"cv_auc_mean": round(cv_auc.mean(), 4), "cv_auc_std": round(cv_auc.std(), 4),
                      "test_auc": round(roc_auc_score(y_te, m.predict_proba(X_te)[:, 1]), 4)}
    best_name = max(perf, key=lambda k: perf[k]["cv_auc_mean"])
    best = models[best_name]

    # --- risk tiers: cut-offs set on TRAIN scores, evaluated on held-out TEST ----
    p_tr = best.predict_proba(X_tr)[:, 1]
    p_te = best.predict_proba(X_te)[:, 1]
    cuts = np.quantile(p_tr, [0.4, 0.8])
    tiers = ["Low", "Medium", "High"]
    tier_te = pd.Series(pd.cut(p_te, [-np.inf, *cuts, np.inf], labels=tiers), index=X_te.index)
    te = X_te.assign(Claim=y_te, Tier=tier_te, Score=p_te)
    seg = te.groupby("Tier", observed=True).agg(policies=("Claim", "size"), claims=("Claim", "sum"),
                                                claim_rate=("Claim", "mean"), avg_score=("Score", "mean"))
    seg["share_policies"] = seg.policies / seg.policies.sum()
    seg["share_claims"] = seg.claims / seg.claims.sum()
    base = y_te.mean()
    seg["relativity"] = seg.claim_rate / base
    seg.to_csv(OUT / "risk_tiers_test.csv")

    # tier profile (what drives a High tier) on test set
    prof = te.groupby("Tier", observed=True).agg(
        median_size_m2=("Log_Dimension", lambda s: float(np.expm1(s.median()))),
        pct_type4=("Building_Type", lambda s: (s == "4").mean()),
        pct_residential=("Residential", "mean"),
        pct_rural=("Settlement", lambda s: (s == "R").mean()))
    prof.to_csv(OUT / "risk_tier_profile.csv")

    # univariate claim frequency by building type & settlement (whole data)
    by_type = d.groupby("Building_Type")["Claim"].agg(["mean", "size"])
    by_settle = d.groupby("Settlement")["Claim"].agg(["mean", "size"])
    d["Size_Band"] = pd.qcut(d["Building_Dimension"], 5,
                             labels=["XS (<=457m2)", "S", "M", "L", "XL (>2,787m2)"])
    by_size = d.groupby("Size_Band", observed=True)["Claim"].agg(["mean", "size"])
    zones = d.groupby("Geo_Zone")["Claim"].agg(["mean", "size"])
    zones_big = zones[zones["size"] >= 100].sort_values("mean")

    # permutation importance of the best model on test
    from sklearn.inspection import permutation_importance
    pi = permutation_importance(best, X_te, y_te, scoring="roc_auc", n_repeats=10, random_state=SEED)
    imp = pd.Series(pi.importances_mean, index=X_te.columns).sort_values(ascending=False)
    imp.to_csv(OUT / "feature_importance.csv")

    results["part_b"] = {
        "policies": int(len(d)), "base_claim_rate": round(float(y.mean()), 4),
        "test_policies": int(len(y_te)), "test_claim_rate": round(float(base), 4),
        "models": perf, "best_model": best_name,
        "tier_cutoffs_score": [round(float(c), 4) for c in cuts],
        "tiers_test": seg.round(4).to_dict(orient="index"),
        "high_vs_low_claim_rate_ratio": round(float(seg.loc["High", "claim_rate"] / seg.loc["Low", "claim_rate"]), 2),
        "claim_rate_by_building_type": by_type["mean"].round(4).to_dict(),
        "claim_rate_by_settlement": by_settle["mean"].round(4).to_dict(),
        "claim_rate_by_size_band": by_size["mean"].round(4).to_dict(),
        "geo_zones_n100": int(len(zones_big)),
        "geo_zone_claim_rate_range": [round(float(zones_big["mean"].min()), 4), round(float(zones_big["mean"].max()), 4)],
        "top_features": imp.head(5).round(4).to_dict(),
        "tier_profile": prof.round(3).to_dict(orient="index"),
    }

    # --- Figure B1: claim frequency by building type and size ---------------------
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True)
    for ax, s, title in [(axes[0], by_type, "by building type"), (axes[1], by_size, "by building size (quintiles)")]:
        bars = ax.bar([str(i) if title.startswith("by building t") else i for i in s.index], s["mean"], color=BLUE, width=0.6)
        ax.bar_label(bars, labels=[f"{v:.0%}" for v in s["mean"]], padding=3, fontsize=9, color=INK)
        ax.axhline(y.mean(), color=ORANGE, lw=2)
        ax.set_title(f"Claim frequency {title}", loc="left", fontsize=11)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
        ax.tick_params(axis="x", labelsize=8.5)
    axes[0].set_xticks(range(4), [f"Type {i}" for i in by_type.index])
    axes[1].text(-0.4, y.mean() + 0.012, f"Portfolio avg {y.mean():.1%}", ha="left", fontsize=8.5, color=INK)
    axes[0].set_ylim(0, 0.55)
    fig.savefig(FIG / "B1_claim_frequency_drivers.png")
    plt.close(fig)

    # --- Figure B2: risk tiers on held-out test -----------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4))
    bars = axes[0].bar(seg.index.astype(str), seg.claim_rate, color=[ "#9ec5f3", "#4f95e6", "#1c5fb0"], width=0.6)
    axes[0].bar_label(bars, labels=[f"{v:.0%}" for v in seg.claim_rate], padding=3, fontsize=9.5, color=INK)
    axes[0].axhline(base, color=ORANGE, lw=2)
    axes[0].text(-0.42, base + 0.012, f"Avg {base:.0%}", ha="left", fontsize=8.5, color=INK)
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
    axes[0].set_ylim(0, max(seg.claim_rate) * 1.25)
    axes[0].set_title("Claim rate by risk tier (test set)", loc="left", fontsize=11)
    x = np.arange(3)
    w = 0.36
    b1 = axes[1].bar(x - w / 2 - 0.01, seg.share_policies, w, color="#c9c9c9", label="Share of policies")
    b2 = axes[1].bar(x + w / 2 + 0.01, seg.share_claims, w, color=BLUE, label="Share of claims")
    for b in (b1, b2):
        axes[1].bar_label(b, labels=[f"{v:.0%}" for v in b.datavalues], padding=3, fontsize=9, color=INK)
    axes[1].set_xticks(x, seg.index.astype(str))
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
    axes[1].set_ylim(0, 0.6)
    axes[1].legend(loc="upper left", ncols=2, fontsize=8.5)
    axes[1].set_title("Policies vs claims captured", loc="left", fontsize=11)
    fig.savefig(FIG / "B2_risk_tiers.png")
    plt.close(fig)

    # --- Figure B3: feature importance ----------------------------------------------
    nice = {"Log_Dimension": "Building size", "Geo_Zone": "Geo zone", "Building_Type": "Building type",
            "Building_Age": "Building age", "Insured_Period": "Insured period", "Windows": "No. of windows",
            "Residential": "Residential", "YearOfObservation": "Policy year", "Settlement": "Settlement (urban/rural)",
            "Building_Fenced": "Fenced", "Garden": "Garden", "Building_Painted": "Painted"}
    top = imp.head(8)[::-1]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.barh([nice.get(i, i) for i in top.index], top.values, color=BLUE, height=0.6)
    ax.set_xlabel("Drop in test AUC when feature is shuffled")
    ax.set_title(f"What drives claim risk ({best_name}, permutation importance)", loc="left", fontsize=11)
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "B3_feature_importance.png")
    plt.close(fig)


def main() -> dict:
    results: dict = {}
    part_a(results)
    part_b(results)
    (OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=float))
    return results


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, ensure_ascii=False, default=float))
