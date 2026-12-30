"""Step 1: clean the public MAIB occurrence database (UK, 2013-2021).

Input : data/raw/maib_2013_2021.xlsx  (sheet 'NoRepeatedOccurrences')
Output: data/processed/vessel_events.csv  (one row per occurrence x vessel)
        data/processed/occurrences.csv    (one row per occurrence)
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/maib_2013_2021.xlsx"
OUT = ROOT / "data/processed"

COLS = {
    "ID (red if unique occurrence, not red for example when there are more people or vessels involved in the same accident)": "occ_id",
    "Vessel ID Unique Per Vessel in an Occurrence": "vessel_id",
    "Date of casualty 346": "date",
    "Nature occurrence 359": "nature",
    "Occurrence severity 365": "severity",
    "Casualty Event Level 1 520": "event",
    "Occurrence location Level 2 354": "location",
    "Port of accident Level 2 4209": "port",
    "Latitude Decimal Degrees 367": "lat",
    "Longitude Decimal Degrees 368": "lon",
    "Natural light 204": "light",
    "Sea state 205": "sea_state",
    "Visibility 207": "visibility",
    "Simple Flag": "flag",
    "Ship craft type Level1 490": "ship_l1",
    "Ship craft type Level2 490": "ship_l2",
    "Ship craft type Level3 490": "ship_l3",
    "Gross tonnage 444 (default vessel sizes at 0, 100 and 500gt)": "gt",
    "Year of build 495": "year_built",
    "Lives lost Total 84": "lives_lost",
    "People injured Total 96": "injured",
    "Did the ship sink 14": "sank",
    "Poll quantity-cargo 29": "poll_cargo",
}

SEVERITY_ORDER = ["Marine incident", "Less serious", "Serious", "Very serious"]


def tidy(s):
    """Normalise spacing/case so 'Grounding/ Stranding' == 'Grounding / stranding'."""
    if pd.isna(s):
        return s
    s = re.sub(r"\s*/\s*", " / ", str(s).strip())
    s = re.sub(r"\s+", " ", s)
    return s[:1].upper() + s[1:].lower()


def to_date(v):
    if isinstance(v, (int, float)) and not pd.isna(v):  # Excel serial date
        return pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(v))
    return pd.to_datetime(v, errors="coerce")


def main(raw=RAW):
    df = pd.read_excel(raw, sheet_name="NoRepeatedOccurrences")
    df.columns = [c.strip() for c in df.columns]
    cols = {k.strip(): v for k, v in COLS.items()}
    df = df[list(cols)].rename(columns=cols)

    df["date"] = df["date"].map(to_date)
    df = df.dropna(subset=["date", "occ_id"])
    for c in ["severity", "event", "ship_l1", "ship_l2", "ship_l3", "light", "nature"]:
        df[c] = df[c].map(tidy)
    df["flag"] = df["flag"].replace({"Non UK": "Non-UK", "None / Unknown": "Unknown"})
    df["event"] = df["event"].replace({"Damage to ship or equipment": "Damage / loss of equipment"})
    df.loc[df["nature"].eq("Occupational accident"), "event"] = "Occupational accident"
    df["event"] = df["event"].fillna("Other / unknown")
    df["severity"] = pd.Categorical(df["severity"], SEVERITY_ORDER, ordered=True)
    df["serious_plus"] = df["severity"].isin(["Serious", "Very serious"]).astype(int)
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["year"] = df["date"].dt.year
    for c in ["gt", "year_built", "lives_lost", "injured", "lat", "lon"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df.loc[(df["year_built"] < 1900) | (df["year_built"] > 2022), "year_built"] = pd.NA
    df["vessel_age"] = df["year"] - df["year_built"]
    # real codes look like "0 - Calm glassy"; a bare "0" is an empty field, not a calm sea
    df["sea_force"] = pd.to_numeric(df["sea_state"].astype(str).str.extract(r"^(\d)\s*-")[0], errors="coerce")
    df["is_cargo"] = df["ship_l1"].eq("Cargo ship").astype(int)

    # one row per occurrence x vessel (the sheet also repeats rows per injured person)
    ve = df.sort_values("date").drop_duplicates(["occ_id", "vessel_id"])
    # one row per occurrence: cargo flag = any cargo ship involved, casualties summed over vessels
    occ = ve.groupby("occ_id").agg(
        date=("date", "first"), month=("month", "first"), year=("year", "first"),
        nature=("nature", "first"), severity=("severity", "max"), event=("event", "first"),
        port=("port", "first"), light=("light", "first"), sea_force=("sea_force", "first"),
        cargo_involved=("is_cargo", "max"), lives_lost=("lives_lost", "sum"),
        injured=("injured", "sum"), n_vessels=("vessel_id", "nunique"),
    ).reset_index()
    occ["serious_plus"] = occ["severity"].isin(["Serious", "Very serious"]).astype(int)

    OUT.mkdir(parents=True, exist_ok=True)
    ve.to_csv(OUT / "vessel_events.csv", index=False)
    occ.to_csv(OUT / "occurrences.csv", index=False)
    print(f"raw rows {len(df):,} -> vessel-events {len(ve):,} -> occurrences {len(occ):,}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
