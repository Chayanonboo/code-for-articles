"""Step 3: automated monthly Marine Cargo Risk report (self-contained HTML).

Usage:  python src/monthly_report.py               # latest month in the data
        python src/monthly_report.py --month 2021-09
Runs after clean.py; scheduled monthly by .github/workflows/monthly-report.yml
"""
import argparse
import base64
import html
import io
from pathlib import Path

import pandas as pd

from analyze import load_cargo, monthly_series
from style import BLUE, INK, RED, GRAY, plt

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"


def pct(a, b):
    return "n/a" if not b else f"{(a - b) / b:+.0%}"


def trend_png(m, month):
    s = m.loc[:month].tail(24)
    x = pd.PeriodIndex(s.index, freq="M").to_timestamp()
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(x, s["events"], color=BLUE, lw=2, marker="o", ms=4, label="Events / month")
    ax.plot(x, s["ucl"], color=GRAY, lw=1.5, ls="--", label="Control limit (24-mo mean + 2 SD)")
    ax.scatter(x[-1:], s["events"].iloc[-1:], s=80, color=RED if s["flag"].iloc[-1] else INK, zorder=3, edgecolor="white", lw=2)
    ax.set_title("Last 24 months"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def table(df):
    return df.to_html(index=False, border=0, classes="t", escape=True)


def build(month=None):
    c = load_cargo()
    m = monthly_series(c)
    month = month or m.index[-1]
    if month not in m.index:
        raise SystemExit(f"{month} not in data ({m.index[0]}..{m.index[-1]})")
    p = pd.Period(month, "M")
    cur, prev, ly = m.loc[month], m.get("events").get(str(p - 1), 0), m.get("events").get(str(p - 12), 0)
    base = m.loc[:month].iloc[-13:-1]
    this = c[c.month == month]
    last12 = c[(c.month > str(p - 13)) & (c.month < month)]

    status = ("ABOVE control limit - investigate", "#b42318") if cur.flag else ("Within normal range", "#0b6b2b")
    mix = (this.event.value_counts().rename("This month").to_frame()
           .join((last12.event.value_counts() / 12).round(1).rename("12-mo monthly avg"), how="outer").fillna(0)
           .sort_values("This month", ascending=False).reset_index().rename(columns={"event": "Event type"}))
    mix["This month"] = mix["This month"].astype(int)
    ports = this[~this.port.isin(["Other", "Unknown"])].port.value_counts().head(5).rename_axis("Port").reset_index(name="Events")
    sev = this[this.serious_plus == 1][["date", "port", "ship_l3", "event", "severity"]].copy()
    sev["date"] = sev["date"].dt.strftime("%Y-%m-%d")
    sev.columns = ["Date", "Port", "Ship type", "Event", "Severity"]
    rr = this.groupby("ship_group").size().rename("Events").rename_axis("Ship type").reset_index().sort_values("Events", ascending=False)

    kpi = [("Cargo-ship events", int(cur.events), f"{pct(cur.events, prev)} vs last month · {pct(cur.events, ly)} vs same month last year"),
           ("Serious / Very serious", int(cur.serious_plus), f"12-mo avg {base.serious_plus.mean():.1f} / month"),
           ("vs 12-month average", f"{pct(cur.events, base.events.mean())}", f"12-mo avg {base.events.mean():.1f} events / month"),
           ("Control limit", f"{cur.ucl:.1f}", "events / month (mean + 2 SD of prior 24 months)")]
    tiles = "".join(f'<div class="k"><div class="kl">{html.escape(a)}</div><div class="kv">{html.escape(str(b))}</div><div class="ks">{html.escape(s)}</div></div>' for a, b, s in kpi)

    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Marine Cargo Risk Report {month}</title>
<style>body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#191919;max-width:900px;margin:32px auto;padding:0 20px;line-height:1.5}}
h1{{font-size:24px;margin:0}} h2{{font-size:16px;margin-top:28px;border-bottom:1px solid #e6e6e6;padding-bottom:4px}}
.sub{{color:#666}} .st{{display:inline-block;padding:4px 10px;border-radius:6px;color:#fff;font-weight:600;margin:12px 0}}
.ks,.kl{{color:#666;font-size:12px}} .kv{{font-size:28px;font-weight:700}} .kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.k{{border:1px solid #e6e6e6;border-radius:8px;padding:12px}} .t{{border-collapse:collapse;width:100%;font-size:13px}}
.t th{{text-align:left;color:#666;font-weight:600;border-bottom:1px solid #ccc;padding:4px 8px}} .t td{{border-bottom:1px solid #eee;padding:4px 8px}}
.note{{color:#666;font-size:12px;margin-top:32px}} img{{max-width:100%}}</style></head><body>
<h1>Marine Cargo Risk Report · {p.strftime('%B %Y')}</h1>
<div class="sub">Cargo ships (general cargo, container, Ro-Ro cargo, bulk, tankers) · UK waters · auto-generated</div>
<div class="st" style="background:{status[1]}">Status: {status[0]}</div>
<div class="kpis">{tiles}</div>
<h2>Trend</h2><img alt="Monthly cargo-ship events, last 24 months, with control limit" src="data:image/png;base64,{trend_png(m, month)}">
<h2>Event mix</h2>{table(mix)}
<h2>By ship type</h2>{table(rr)}
<h2>Top ports this month</h2>{table(ports) if len(ports) else '<p>No port recorded.</p>'}
<h2>Serious / Very serious events</h2>{table(sev) if len(sev) else '<p>None this month.</p>'}
<p class="note">Source: UK Marine Accident Investigation Branch (MAIB) occurrence database, 2013-2021, public data under the Open Government Licence.
Counts are vessel-level events reported to MAIB, not exposure-adjusted rates.</p></body></html>"""
    REP.mkdir(exist_ok=True)
    out = REP / f"cargo_risk_report_{month}.html"
    out.write_text(doc, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  events={int(cur.events)} flag={bool(cur.flag)}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="YYYY-MM (default: latest month in data)")
    build(ap.parse_args().month)
