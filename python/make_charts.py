"""
make_charts.py
Static charts for the README and docs (docs/images/*.png), drawn from the
SQL outputs in data/processed/. Colours follow the project page palette.

Usage:  python python/make_charts.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

PAPER, INK, MUTED, TRACK = "#f7f4ec", "#1d1a17", "#574f46", "#dccdb0"
NAVY, TEAL, MUSTARD, RUST = "#27304f", "#216b6c", "#8a6c12", "#c2571f"
plt.rcParams.update({
    "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "text.color": INK, "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": TRACK,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "text.parse_math": False,
})
SRC = "Source: RBA statistical tables, snapshot 1 Dec 2026. Analysis: Owen Tsai."


def note(fig, text=SRC):
    fig.text(0.01, 0.01, text, fontsize=7.5, color=MUTED, ha="left", va="bottom")


# 1. debit share trend (monthly, 12-month average)
cm = pd.read_csv(P / "card_mix_monthly.csv", parse_dates=["period_end"])
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(cm.period_end, cm.debit_share_value * 100, color=TRACK, lw=1, label="Monthly")
ax.plot(cm.period_end, cm.debit_share_value_ma12 * 100, color=NAVY, lw=2, label="12-month average")
last = cm.iloc[-1]
ax.scatter([last.period_end], [last.debit_share_value_ma12 * 100], color=NAVY, s=28, zorder=3)
ax.annotate(f"{last.debit_share_value_ma12:.1%}", (last.period_end, last.debit_share_value_ma12 * 100),
            xytext=(-46, 8), textcoords="offset points", fontsize=9, fontweight="bold")
ax.set_ylabel("Debit share of card purchase value (%)")
ax.set_title("Debit has overtaken credit: debit share of card purchases, 2002 to 2026", loc="left")
ax.legend(frameon=False, loc="upper left")
note(fig, "Source: RBA C1.1 (CCCCSTPV) and C2.1 (CDCPTTV), snapshot 1 Dec 2026. Window function: 12-month moving average.")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "debit_share_trend.png", dpi=200)
plt.close(fig)

# 2. small-merchant MSF by acquirer
c10 = pd.read_csv(P / "msf_by_acquirer_sep2026.csv").dropna(subset=["msf_small_total"])
c10 = c10[c10.msf_small_total > 0].sort_values("msf_small_total")
SHORT = {"Square AU Pty Ltd": "Square", "Worldpay Pty Ltd": "Worldpay", "Checkout.com Australia Pty Ltd": "Checkout.com",
         "Adyen Australia Pty Limited": "Adyen", "Stripe Payments Australia Pty Ltd": "Stripe", "Tyro Payments Limited": "Tyro",
         "ANZ Worldline Australia Pty Ltd": "ANZ Worldline", "Windcave Pty Limited": "Windcave",
         "National Australia Bank Limited": "NAB", "Commonwealth Bank of Australia": "CommBank", "Westpac Banking Corporation": "Westpac"}
c10["name"] = [SHORT.get(a, "First Data" if a.startswith("First Data") else a) for a in c10.acquirer]
med = pd.read_csv(P / "msf_small_merchant_summary.csv").small_median.iloc[0]
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.barh(c10.name, c10.msf_small_total * 100, color=TEAL, height=0.62)
ax.axvline(med * 100, color=INK, lw=1.5, ls="--", zorder=1)
ax.axvline(1.4, color=RUST, lw=1.5, zorder=1)
for y, v in enumerate(c10.msf_small_total):
    ax.text(v * 100 + 0.03, y, f"{v:.2%}", va="center", fontsize=8.5,
            bbox=dict(boxstyle="square,pad=0.15", fc=PAPER, ec="none"), zorder=3)
ax.text(med * 100 - 0.02, len(c10) - 0.35, f"Median {med:.2%}", fontsize=8.5, fontweight="bold", ha="right", va="bottom")
ax.text(1.4, len(c10) - 0.35, "Single-rate average 1.4% (RBA)", fontsize=8.5, color=RUST, ha="center", va="bottom")
ax.set_ylim(-0.6, len(c10) + 0.4)
ax.set_xlabel("Total merchant service fees for small merchants (% of value)")
ax.set_xlim(0, 1.8)
ax.grid(axis="y", visible=False)
ax.set_title("Small-merchant fees range from 0.79% to 1.47% across 12 large acquirers", loc="left")
note(fig, "Source: RBA C10 Large Acquirer Merchant Service Fees (CMSFSTOT), Jul-Sep 2026 quarter; RBA Conclusions Paper Ch.6.")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "msf_by_acquirer.png", dpi=200)
plt.close(fig)

# 3. interchange before vs new cap
fig, ax = plt.subplots(figsize=(8, 3.6))
cats = ["Domestic debit", "Domestic consumer credit", "Foreign-issued cards"]
before = [0.0882906729142622, 0.4988426641406229, 1.761010582233233]
cap = [0.16, 0.30, 1.00]
y = range(len(cats))
ax.barh([i + 0.18 for i in y], before, height=0.34, color=NAVY, label="Effective rate before (Sep-2026 qtr, card-present)")
ax.barh([i - 0.18 for i in y], cap, height=0.34, color=MUSTARD, label="New cap")
for i in y:
    ax.text(before[i] + 0.02, i + 0.18, f"{before[i]:.3f}%", va="center", fontsize=8.5)
    ax.text(cap[i] + 0.02, i - 0.18, f"{cap[i]:.2f}%", va="center", fontsize=8.5)
ax.set_yticks(list(y), cats)
ax.invert_yaxis()
ax.set_xlim(0, 2.1)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Interchange as % of transaction value")
ax.legend(frameon=False, loc="upper right", fontsize=8.5)
ax.set_title("Debit already sits below its new cap; credit and foreign cards fall", loc="left")
note(fig, "Source: RBA C12 interchange fees (Visa, Mastercard, eftpos), Sep-2026 qtr; caps from RBA Conclusions Paper Ch.3 (domestic 1 Oct 2026, foreign 1 Apr 2027).")
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(OUT / "interchange_vs_caps.png", dpi=200)
plt.close(fig)

# 4. tornado
t = pd.read_csv(P / "sensitivity_tornado.csv").sort_values("swing")
t = t[t.swing > 0]
base = t.base_net_change.iloc[0]
fig, ax = plt.subplots(figsize=(8, 4.4))
names = t.parameter.str.replace(r" \(A\$\)", "", regex=True).str.replace("IF before", "Interchange before").str.replace("Pass-through of IF savings to the cafe", "Pass-through of interchange saving")
for i, r in enumerate(t.itertuples()):
    lo, hi = r.net_change_at_low - base, r.net_change_at_high - base
    ax.barh(i, lo, color=TEAL, height=0.6)
    ax.barh(i, hi, color=RUST, height=0.6)
ax.set_yticks(range(len(t)), names, fontsize=8.5)
ax.axvline(0, color=INK, lw=1)
ax.set_xlabel(f"Change in net annual card cost vs the illustrative merchant (A$; base = A${base:,.0f} a year)")
ax.grid(axis="y", visible=False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=TEAL, label="Parameter at its low value"), Patch(color=RUST, label="Parameter at its high value")],
          frameon=False, loc="lower right", fontsize=8.5)
fig.suptitle("Prior surcharge and turnover drive the result", x=0.01, ha="left", fontweight="bold")
note(fig, "One parameter at a time, others at base. MSF level and average ticket do not change the net result (swing A$0).")
fig.tight_layout(rect=(0, 0.04, 1, 0.95))
fig.savefig(OUT / "tornado.png", dpi=200)
plt.close(fig)

# 5. scenario heatmap (27 core scenarios, 90% card)
s = pd.read_csv(P / "scenarios_81.csv")
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
for ax, (lab, sid) in zip(axes, [("No surcharge", "S1"), ("1.0% surcharge (27 core)", "S2"), ("1.5% surcharge", "S3")]):
    d = s[s.scenario_id.str.startswith(sid) & (s.card_share == 0.9)]
    pv = d.pivot(index="turnover", columns="pass_through", values="net_change_annual")
    ax.imshow(pv.values, cmap="BrBG_r", vmin=-14000, vmax=14000, aspect="auto")
    for i in range(3):
        for j in range(3):
            v = pv.values[i, j]
            ax.text(j, i, ("-" if v < 0 else "") + f"A${abs(v):,.0f}", ha="center", va="center", fontsize=8.5,
                    color="white" if abs(v) > 9000 else INK)
    ax.set_xticks(range(3), ["0%", "50%", "100%"])
    ax.set_xlabel("Pass-through")
    ax.set_title(lab, fontsize=10, loc="left")
    ax.grid(False)
axes[0].set_yticks(range(3), ["A$250k", "A$500k", "A$1m"])
axes[0].set_ylabel("Annual turnover")
fig.suptitle("Net annual change in card cost, illustrative merchant with 90% card sales", x=0.01, ha="left", fontweight="bold")
note(fig, "Positive = cost rises. Model: data/processed/scenarios_81.csv (DuckDB scenario engine, verified against the Excel model).")
fig.tight_layout(rect=(0, 0.05, 1, 0.95))
fig.savefig(OUT / "scenario_heatmap.png", dpi=200)
plt.close(fig)
print("charts:", sorted(p.name for p in OUT.glob("*.png")))
