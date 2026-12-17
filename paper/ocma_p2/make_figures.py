"""Generate publication-grade figures for OCMA-P2 (vector PDF + 300-dpi PNG)."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np

OUT = Path(__file__).resolve().parent / "figs"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": 8.5,
    "axes.titlesize": 10.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# Colorblind-safe Okabe-Ito palette
BLUE = "#0072B2"
ORANGE = "#D55E00"
TEAL = "#009E73"
GOLD = "#E69F00"
PURPLE = "#CC79A7"
SKY = "#56B4E9"
DARK = "#222222"
MUTED = "#555555"


def _save(fig: plt.Figure, stem: str) -> None:
    fig.savefig(OUT / f"{stem}.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_fig1() -> None:
    """Fig 1: Built at 7.6 in width (0.855x at 6.5 in print) so all fonts stay >= 6.1 pt."""
    fig, ax = plt.subplots(figsize=(7.6, 3.55))
    ax.set_xlim(0, 10.8)
    ax.set_ylim(0, 4.75)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_color=DARK):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.12",
                           facecolor=fc, edgecolor=ec, linewidth=1.2)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h - 0.14, title, ha="center", va="top",
                fontsize=8.2, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + (h - 0.34) / 2, body, ha="center", va="center",
                fontsize=7.2, color=DARK, linespacing=1.26)

    # Left: Problem
    box(0.10, 0.35, 2.65, 3.95, "1. Bottlenecks & Risk",
        "• Siloed lab/theory code\n"
        "• Unconstrained AI:\n"
        "  unit & solver errors\n"
        "• Runnable API ≠\n"
        "  valid biophysics\n"
        "• Synthetic tests fail\n"
        "  real-repo transfer",
        "#FFF5F0", ORANGE, ORANGE)

    # Center: Closed Verification Loop
    loop_bg = FancyBboxPatch((3.10, 0.28), 4.75, 4.10, boxstyle="round,pad=0.05,rounding_size=0.14",
                             facecolor="#F2F7FB", edgecolor=BLUE, linewidth=1.3, linestyle="--")
    ax.add_patch(loop_bg)
    ax.text(5.475, 4.26, "2. OCMA + JaxFNE Closed Loop", ha="center", va="top",
            fontsize=8.6, fontweight="bold", color=BLUE)

    box(3.26, 2.48, 2.02, 1.28, "JaxFNE Grammar",
        "Typed state H, units,\nconstruct/simulate",
        "white", BLUE)
    box(5.66, 2.48, 2.02, 1.28, "Prereg. Criteria",
        "Fresh seeds, margins,\nnegative controls",
        "white", TEAL)
    box(3.26, 0.50, 2.02, 1.32, "OCMA Council",
        "24-factor ontology,\npath:line, shuffle null",
        "white", BLUE)
    box(5.66, 0.50, 2.02, 1.32, "Cost-Aware Audits",
        "Single-pass baseline\n& transfer checks",
        "white", GOLD)

    kw = dict(arrowstyle="-|>", lw=1.2, color=BLUE, mutation_scale=9)
    ax.annotate("", xy=(5.62, 3.12), xytext=(5.31, 3.12), arrowprops=kw)
    ax.annotate("", xy=(6.67, 1.86), xytext=(6.67, 2.44), arrowprops=kw)
    ax.annotate("", xy=(5.31, 1.16), xytext=(5.62, 1.16), arrowprops=kw)
    ax.annotate("", xy=(4.27, 2.44), xytext=(4.27, 1.86), arrowprops=kw)

    # Right: Outcomes & OCMA-P3 bridge
    box(8.20, 2.42, 2.50, 1.88, "3. Qualified Models",
        "• 10 neural models\n"
        "• API vs science split\n"
        "• Honest PASS/off/FAIL\n"
        "• 88-paper audit",
        "#F1FBF6", TEAL, TEAL)
    box(8.20, 0.35, 2.50, 1.72, "4. Bridge to OCMA-P3",
        "• JNWB v0.3.1\n  (272 public exports)\n"
        "• 1 executed + 9\n  shortlisted DANDI sets",
        "#F7F4FB", PURPLE, PURPLE)

    ax.annotate("", xy=(3.07, 2.32), xytext=(2.78, 2.32),
                arrowprops=dict(arrowstyle="-|>", lw=1.4, color=DARK, mutation_scale=10))
    ax.annotate("", xy=(8.17, 3.35), xytext=(7.88, 3.20),
                arrowprops=dict(arrowstyle="-|>", lw=1.3, color=TEAL, mutation_scale=10))
    ax.annotate("", xy=(8.17, 1.21), xytext=(7.88, 1.21),
                arrowprops=dict(arrowstyle="-|>", lw=1.3, color=PURPLE, mutation_scale=10))

    _save(fig, "fig1_framework")


def make_fig2() -> None:
    """Fig 2: 10-paper OCMA-RF100 quantitative fidelity decomposition + strict preregistered gates."""
    import json

    receipt_path = (
        Path(__file__).resolve().parents[2]
        / "evidence"
        / "ocma2_fidelity"
        / "ocma_rf100_council_2026-12-16.json"
    )
    receipt = json.loads(receipt_path.read_text())
    meta = {
        "brunel2000": ("Brunel (2000)", "PASS", "Cond. (9/9)", True, "cond"),
        "caminos": ("Tahvili et al. (2026)", "PASS", "PASS v7 (4/5)", True, "pass"),
        "liang2015_pknmm": ("Liang et al. (2015)", "PASS", "Mixed (4/5)", True, "cond"),
        "jansenrit1995": ("Jansen & Rit (1995)", "GAP", "PASS (4/4)", False, "pass"),
        "izhikevich2003": ("Izhikevich (2003)", "PASS", "9/12 v7", True, "cond"),
        "vogels2011": ("Vogels et al. (2011)", "PASS", "Off (2/3)", True, "off"),
        "wacongne2012": ("Wacongne et al. (2012)", "PASS", "Mixed (4/8)", True, "cond"),
        "potjans2014": ("Potjans & Diesmann (2014)", "PASS", "Off (3/7)", True, "off"),
        "soplata2017": ("Soplata et al. (2017)", "PASS", "Mixed (1/5)", True, "cond"),
        "destexhe2009": ("Destexhe (2009)", "PASS", "FAIL (6/16; 0/5s)", True, "fail"),
    }

    papers = []
    for row in receipt["papers"]:
        pid = row["id"]
        label, api_txt, gate_txt, api_ok, gtier = meta[pid]
        rs = list(row["raters"].values())
        a1 = float(np.mean([r["ax1"] for r in rs]))
        a2 = float(np.mean([r["ax2"] for r in rs]))
        a3 = float(np.mean([r["ax3"] for r in rs]))
        a4 = float(row["ax4_deterministic"])
        papers.append((
            label, a1, a2, a3, a4,
            int(row["total_median"]), int(row["total_min"]), int(row["total_max"]),
            api_txt, gate_txt, api_ok, gtier,
        ))

    fig, (ax_bar, ax_gate) = plt.subplots(
        1, 2, figsize=(7.6, 4.55), sharey=True,
        gridspec_kw={"width_ratios": [1.75, 1.0], "wspace": 0.06},
    )
    y = np.arange(len(papers))[::-1]

    tier_colors = {"pass": TEAL, "cond": GOLD, "off": SKY, "fail": ORANGE}

    ax1_vals = np.array([p[1] for p in papers])
    ax2_vals = np.array([p[2] for p in papers])
    ax3_vals = np.array([p[3] for p in papers])
    ax4_vals = np.array([p[4] for p in papers])

    h = 0.64
    ax_bar.barh(y, ax1_vals, height=h, color=BLUE, alpha=0.88, label="Eq/Params (0–25)", zorder=2)
    ax_bar.barh(y, ax2_vals, left=ax1_vals, height=h, color=SKY, alpha=0.92, label="API/Num (0–25)", zorder=2)
    ax_bar.barh(y, ax3_vals, left=ax1_vals + ax2_vals, height=h, color=TEAL, alpha=0.88, label="Qual. Regimes (0–25)", zorder=2)
    ax_bar.barh(y, ax4_vals, left=ax1_vals + ax2_vals + ax3_vals, height=h, color=GOLD, alpha=0.90, label="Quant. Tol. k/m (0–25)", zorder=2)

    for yi, (_, a1, a2, a3, a4, med, lo, hi, api_txt, gate_txt, api_ok, gtier) in zip(y, papers):
        mean_tot = a1 + a2 + a3 + a4
        ax_bar.plot([lo, hi], [yi, yi], color=DARK, lw=1.35, solid_capstyle="round", zorder=3)
        ax_bar.plot([lo, lo], [yi - 0.12, yi + 0.12], color=DARK, lw=1.15, zorder=3)
        ax_bar.plot([hi, hi], [yi - 0.12, yi + 0.12], color=DARK, lw=1.15, zorder=3)
        ax_bar.plot(med, yi, marker="D", markersize=3.8, markerfacecolor="white",
                    markeredgecolor=DARK, markeredgewidth=1.0, zorder=4)
        ax_bar.text(max(hi, mean_tot) + 1.8, yi, f"{med} [{lo}–{hi}]",
                    ha="left", va="center", fontsize=7.3, fontweight="bold", color=DARK, zorder=5,
                    bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=1.0))

        # Right panel: API badge + Strict Gate badge
        ac = TEAL if api_ok else SKY
        ax_gate.barh(yi, 0.72, left=0.04, height=h, color=ac, alpha=0.22, edgecolor=ac, lw=1.1)
        ax_gate.text(0.40, yi, api_txt, ha="center", va="center", fontsize=7.3, fontweight="bold", color=DARK)

        gc = tier_colors[gtier]
        ax_gate.barh(yi, 1.54, left=0.86, height=h, color=gc, alpha=0.26, edgecolor=gc, lw=1.1)
        ax_gate.text(1.63, yi, gate_txt, ha="center", va="center", fontsize=7.2, color=DARK)

    suite_med = float(receipt["suite_summary"]["rf100_median_of_medians"])
    ax_bar.axvline(suite_med, color=MUTED, ls="--", lw=1.0, zorder=1)
    ax_bar.text(suite_med, 1.01, f"Med {int(suite_med)}",
                transform=ax_bar.get_xaxis_transform(), clip_on=False,
                ha="center", va="bottom", fontsize=7.0, color=MUTED)
    ax_bar.set_yticks(y)
    ax_bar.set_yticklabels([p[0] for p in papers], fontsize=7.9, fontweight="bold")
    ax_bar.set_xlim(0, 118)
    ax_bar.set_xticks([0, 25, 50, 75, 100])
    ax_bar.set_xlabel("OCMA-RF100 Fidelity Score (median [min–max], 3 raters)")
    ax_bar.set_title("A. Decomposed Quantitative Fidelity", loc="left", pad=15, fontsize=9.2)
    ax_bar.tick_params(axis="y", length=0)

    ax_gate.set_xlim(0, 2.46)
    ax_gate.set_xticks([0.40, 1.63])
    ax_gate.set_xticklabels(["API", "Strict Gate (k/m)"], fontsize=7.9, fontweight="bold")
    ax_gate.xaxis.tick_top()
    ax_gate.tick_params(axis="both", length=0)
    ax_gate.set_title("B. Strict Gates", loc="left", pad=22, fontsize=9.2)
    for sp in ["left", "bottom", "top", "right"]:
        ax_gate.spines[sp].set_visible(False)

    ax_bar.legend(loc="upper center", bbox_to_anchor=(0.68, -0.15), ncol=4, frameon=False, fontsize=7.3)
    _save(fig, "fig2_ten_paper_matrix")


def make_fig3() -> None:
    """Fig 3: OCMA-J24.1 council Krippendorff alpha vs shuffle null and R2 cross-family sensitivity."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.2), gridspec_kw={"width_ratios": [1.35, 1.0]})

    groups = ["H1\n(Mechanism)", "H2\n(Replication)", "H3\n(Criteria)"]
    x = np.arange(len(groups))
    w = 0.28

    r1 = np.array([0.8438, 0.8803, 0.8146])
    r1_lo = r1 - np.array([0.7758, 0.8333, 0.7710])
    r1_hi = np.array([0.8893, 0.9179, 0.8503]) - r1
    r1_p95 = np.array([0.2827, 0.1063, 0.2844])

    fb = np.array([0.9391, 0.9706, 0.9406])
    fb_lo = fb - np.array([0.9123, 0.9514, 0.9267])
    fb_hi = np.array([0.9587, 0.9837, 0.9524]) - fb
    fb_p95 = np.array([0.3003, 0.1142, 0.4284])

    ax1.bar(x - w / 2, r1, width=w, color=BLUE, label="Round 1 (independent, n=88)")
    ax1.errorbar(x - w / 2, r1, yerr=[r1_lo, r1_hi], fmt="none", ecolor=DARK, capsize=3, lw=1.1)
    ax1.bar(x + w / 2, fb, width=w, color=TEAL, alpha=0.85, label="Post-feedback (non-indep.)")
    ax1.errorbar(x + w / 2, fb, yerr=[fb_lo, fb_hi], fmt="none", ecolor=DARK, capsize=3, lw=1.1)

    for i in range(len(groups)):
        ax1.hlines(r1_p95[i], i - w, i, colors=ORANGE, linestyles="--", lw=1.6,
                   label="Shuffle null p95 (1,000 draws)" if i == 0 else None)
        ax1.hlines(fb_p95[i], i, i + w, colors=ORANGE, linestyles="--", lw=1.6)
        ax1.text(i - w / 2, r1[i] + r1_hi[i] + 0.025, f"{r1[i]:.2f}", ha="center", va="bottom", fontsize=7.3)
        ax1.text(i + w / 2, fb[i] + fb_hi[i] + 0.025, f"{fb[i]:.2f}", ha="center", va="bottom", fontsize=7.3)

    ax1.set_xticks(x)
    ax1.set_xticklabels(groups)
    ax1.set_ylim(0, 1.15)
    ax1.set_ylabel("Krippendorff $\\alpha$")
    ax1.set_title("A. Council Agreement vs. Shuffle Null", loc="left", pad=10, fontsize=10.0)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, fontsize=7.2)

    # Panel B: Round-2 cross-family rater sensitivity (ABG - ABC, n=25)
    delta = np.array([-0.0643, +0.0025, +0.0509])
    d_lo = delta - np.array([-0.1977, -0.0336, -0.0076])
    d_hi = np.array([+0.0265, +0.0682, +0.1226]) - delta
    y2 = np.arange(len(groups))[::-1]
    ax2.axvline(0.0, color=MUTED, ls=":", lw=1.1)
    ax2.errorbar(delta, y2, xerr=[d_lo, d_hi], fmt="o", color=BLUE, ecolor=DARK,
                 capsize=3.5, markersize=5.5, lw=1.2)
    for yi, dv in zip(y2, delta):
        ax2.text(dv, yi + 0.16, f"{dv:+.4f}", ha="center", va="bottom", fontsize=7.4, color=DARK)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(["H1", "H2", "H3"])
    ax2.set_ylim(-0.4, 2.65)
    ax2.set_xlim(-0.24, 0.18)
    ax2.set_xlabel("$\\Delta\\alpha$ (GLM swap ABG $-$ Haiku ABC)")
    ax2.set_title("B. Cross-Family Rater Sensitivity (n=25)", loc="left", pad=10, fontsize=10.0)

    fig.tight_layout(w_pad=1.8)
    _save(fig, "fig3_council_reliability")


def make_fig4() -> None:
    """Fig 4: Controlled economics (OCMA-2 B6) & synthetic-to-authentic transfer gap (Exp A/B vs C)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.35), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel A: OCMA-2 B6 (n=1,080 trials, 216/arm) with 95% Clopper-Pearson CIs from b6_confirmatory_report
    arms = [
        ("A2", 0.4985 / 216 * 1000, 85.19, 79.73, 89.64, BLUE, "o", (-0.55, 5.2)),
        ("D0", 1.4496 / 216 * 1000, 85.19, 79.73, 89.64, SKY, "s", (-1.55, 5.2)),
        ("R_ast", 1.6134 / 216 * 1000, 85.19, 79.73, 89.64, TEAL, "^", (0.35, 5.2)),
        ("R_comp", 1.7797 / 216 * 1000, 82.87, 77.17, 87.64, ORANGE, "D", (0.35, -6.2)),
        ("D2*", 2.4339 / 216 * 1000, 84.26, 78.70, 88.85, PURPLE, "v", (-0.65, 5.3)),
    ]
    for label, millicost, rate, lo, hi, col, mk, (dx, dy) in arms:
        ax1.errorbar(millicost, rate, yerr=[[rate - lo], [hi - rate]], fmt=mk, color=col,
                     ecolor=col, elinewidth=1.1, capsize=2.8, markersize=6.8,
                     markeredgecolor=DARK, zorder=4)
        ax1.text(millicost + dx, rate + dy, f"{label}\n(${millicost/1000:.4f})",
                 fontsize=7.0, color=DARK)

    ax1.set_xlim(1.0, 13.5)
    ax1.set_ylim(74.0, 93.5)
    ax1.text(0.95, 74.2, "//", fontsize=9.0, fontweight="bold", ha="center", va="center", color=DARK)
    ax1.set_xlabel("Mean Cost per Trial (USD $\\times 10^{-3}$)")
    ax1.set_ylabel("Strict Hidden Pass Rate (%, 95% CI)")
    ax1.set_title("A. OCMA-2 B6 Routing Economics (n=1,080)", loc="left", pad=10, fontsize=10.0)
    ax1.grid(axis="both", alpha=0.22, ls=":")

    # Panel B: Exp A/B (frozen synthetic) vs Exp C (authentic repo bugs) with exact k/n denominators
    metrics = ["Causal / Validated\nSensitivity", "Unconditional\nRescue", "Valid CE\nRate"]
    exp_ab = [39 / 48 * 100, 41 / 48 * 100, 20 / 26 * 100]
    ab_lbl = ["39/48\n(81.2%)", "41/48\n(85.4%)", "20/26\n(76.9%)"]
    exp_c = [0.0, 0.0, 0.0]
    c_lbl = ["0/4\n(0%)", "0/20\n(0%)", "0/5\n(0%)"]

    x = np.arange(len(metrics))
    w = 0.34
    ax2.bar(x - w / 2, exp_ab, width=w, color=TEAL, label="Exp A/B: Synthetic defects")
    ax2.bar(x + w / 2, exp_c, width=w, color=ORANGE, edgecolor=DARK, label="Exp C: Authentic bugs")
    for i, (v, lbl, clbl) in enumerate(zip(exp_ab, ab_lbl, c_lbl)):
        ax2.text(i - w / 2, v + 1.8, lbl, ha="center", va="bottom", fontsize=6.9, fontweight="bold")
        ax2.text(i + w / 2, 2.0, clbl, ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=ORANGE)

    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=7.6)
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("Rate (%)")
    ax2.set_title("B. Synthetic-to-Authentic Transfer Gap", loc="left", pad=10, fontsize=10.0)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92, fontsize=7.1)

    fig.tight_layout(w_pad=1.8)
    _save(fig, "fig4_agentic_economics_and_transfer")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    print("Generated 4 figures in", OUT)
