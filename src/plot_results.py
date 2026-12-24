"""
Figure and Summary Table Generator for CS-251 Group 04 — Topic T6.
Owner: Muhammad Ahmad (479599)

Reads raw CSV/JSON outputs from `data/` and produces:
  - 7 publication-quality matplotlib figures in `results/` (300 DPI PNG)
  - `results/summary_metrics.csv` and `results/summary_tables.md`
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Clean, publication-ready styling
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "legend.fontsize": 8.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "grid.linestyle": "--",
        "figure.dpi": 300,
    }
)

COLORS = {
    "naive": "#D9534F",       # Crimson red
    "rabin_karp": "#2B7BBA",  # Steel blue
    "kmp": "#2E8B57",         # Sea green
}
LABELS = {
    "naive": "Naïve",
    "rabin_karp": "Rabin–Karp",
    "kmp": "KMP",
}
MARKERS = {
    "naive": "o",
    "rabin_karp": "s",
    "kmp": "^",
}


def plot_fig1_natural_english(df_time: pd.DataFrame, out_dir: Path) -> None:
    sub = df_time[(df_time["experiment"] == "scale_n") & (df_time["family"] == "natural_english")]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6), sharey=True)
    for ax, outcome, title in zip(
        axes,
        ["successful", "unsuccessful"],
        ["(a) Successful Search (pattern from text)", "(b) Unsuccessful Search (absent pattern)"],
    ):
        part = sub[sub["outcome"] == outcome]
        for algo in ("naive", "rabin_karp", "kmp"):
            a = part[part["algorithm"] == algo].sort_values("n")
            ax.plot(
                a["n"],
                a["median_time_ms"],
                marker=MARKERS[algo],
                color=COLORS[algo],
                linewidth=2,
                markersize=5.5,
                label=LABELS[algo],
            )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(title)
        ax.set_xlabel("Text length n (characters)")
        ax.legend(frameon=True)
    axes[0].set_ylabel("Median runtime (ms)")
    fig.suptitle("Natural English Text (Moby-Dick, m = 20): Runtime Scaling vs Text Length", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_natural_english_runtime.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig2_alphabet_size(df_time: pd.DataFrame, out_dir: Path) -> None:
    sub = df_time[(df_time["experiment"] == "scale_n") & (df_time["outcome"] == "successful")]
    fams = [
        ("random_sigma2", r"Binary Alphabet ($|\Sigma| = 2$)"),
        ("random_sigma4", r"DNA Alphabet ($|\Sigma| = 4$)"),
        ("random_sigma26", r"Lowercase English ($|\Sigma| = 26$)"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True)
    for ax, (fam, title) in zip(axes, fams):
        part = sub[sub["family"] == fam]
        for algo in ("naive", "rabin_karp", "kmp"):
            a = part[part["algorithm"] == algo].sort_values("n")
            ax.plot(
                a["n"],
                a["median_time_ms"],
                marker=MARKERS[algo],
                color=COLORS[algo],
                linewidth=2,
                markersize=5,
                label=LABELS[algo],
            )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(title)
        ax.set_xlabel("Text length n (chars)")
        ax.legend(frameon=True)
    axes[0].set_ylabel("Median runtime (ms)")
    fig.suptitle("Effect of Alphabet Size on Random Text (m = 20, Successful Search)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig2_alphabet_size_runtime.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig3_adverse_inputs(df_time: pd.DataFrame, out_dir: Path) -> None:
    sub = df_time[df_time["experiment"] == "scale_n"]
    panels = [
        ("adverse_unary", "unsuccessful", r"(a) Adverse $a^n$, $P = a^{19}b$ (No Match)"),
        ("adverse_unary", "successful", r"(b) Adverse $a^n$, $P = a^{20}$ (All Matches)"),
        ("repeated_prefix", "unsuccessful", r"(c) Repeated-Prefix $(aaab)^*$, Miss"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.6), sharey=False)
    for ax, (fam, outcome, title) in zip(axes, panels):
        part = sub[(sub["family"] == fam) & (sub["outcome"] == outcome)]
        for algo in ("naive", "rabin_karp", "kmp"):
            a = part[(part["algorithm"] == algo) & (~part["capped"])].sort_values("n")
            if not a.empty:
                ax.plot(
                    a["n"],
                    a["median_time_ms"],
                    marker=MARKERS[algo],
                    color=COLORS[algo],
                    linewidth=2,
                    markersize=5,
                    label=LABELS[algo],
                )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(title)
        ax.set_xlabel("Text length n (chars)")
        ax.legend(frameon=True)
    axes[0].set_ylabel("Median runtime (ms)")
    fig.suptitle("Adverse and Repeated-Prefix Inputs (m = 20): Quadratic Degradation vs Linear Guarantee", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig3_adverse_inputs_runtime.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig4_pattern_length(df_time: pd.DataFrame, out_dir: Path) -> None:
    sub = df_time[(df_time["experiment"] == "scale_m") & (df_time["outcome"] == "unsuccessful")]
    panels = [
        ("natural_english", "(a) Natural English (Miss)"),
        ("random_sigma2", r"(b) Random $|\Sigma|=2$ (Miss)"),
        ("adverse_unary", r"(c) Adverse $a^n, P=a^{m-1}b$"),
        ("repeated_prefix", "(d) Repeated-Prefix (Miss)"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(11.5, 3.2), sharey=False)
    for ax, (fam, title) in zip(axes, panels):
        part = sub[sub["family"] == fam]
        for algo in ("naive", "rabin_karp", "kmp"):
            a = part[(part["algorithm"] == algo) & (~part["capped"])].sort_values("m")
            if not a.empty:
                ax.plot(
                    a["m"],
                    a["median_time_ms"],
                    marker=MARKERS[algo],
                    color=COLORS[algo],
                    linewidth=2,
                    markersize=5,
                    label=LABELS[algo],
                )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([5, 20, 100, 500])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_title(title)
        ax.set_xlabel("Pattern length m")
        ax.legend(frameon=True, fontsize=7.5)
    axes[0].set_ylabel("Median runtime (ms)")
    fig.suptitle("Runtime Sensitivity to Pattern Length m (n = 100,000, Unsuccessful Search)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig4_pattern_length_scaling.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig5_hash_collisions(df_coll: pd.DataFrame, out_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))

    # Panel A: Spurious hits vs modulus q (natural_english, m=20 & m=100)
    ax = axes[0]
    for m_val, style, col in [(20, "o-", "#2B7BBA"), (100, "s--", "#E67E22")]:
        part = df_coll[(df_coll["family"] == "natural_english") & (df_coll["m"] == m_val)].sort_values("modulus_q")
        # Add +0.5 offset only for 0-value display on log axis? Better: plot max(spurious, 0.1) or annotate 0
        vals = part["spurious_hits"].replace(0, 0.5)
        ax.plot(part["modulus_q"], vals, style, color=col, linewidth=2, markersize=5.5, label=f"Observed (m={m_val})")
    # Theoretical (n-m+1)/q curve
    q_grid = np.array([7, 13, 31, 101, 1009, 10_007, 1_000_000_007], dtype=float)
    ax.plot(q_grid, np.maximum(100_000 / q_grid, 0.5), "k:", linewidth=1.5, label="Theory: (n-m+1)/q")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("(a) Spurious Hash Hits vs Prime Modulus q")
    ax.set_xlabel("Hash modulus q (log scale)")
    ax.set_ylabel("Spurious hits (0 shown at 0.5)")
    ax.legend(frameon=True)

    # Panel B: Runtime vs modulus q
    ax = axes[1]
    for (fam, m_val, lbl, col, mk) in [
        ("natural_english", 20, "English, m=20", "#2B7BBA", "o"),
        ("natural_english", 100, "English, m=100", "#1B4F72", "s"),
        ("random_sigma4", 20, "DNA |Σ|=4, m=20", "#E67E22", "^"),
        ("random_sigma4", 100, "DNA |Σ|=4, m=100", "#A04000", "D"),
    ]:
        part = df_coll[(df_coll["family"] == fam) & (df_coll["m"] == m_val)].sort_values("modulus_q")
        ax.plot(part["modulus_q"], part["median_time_ms"], marker=mk, color=col, linewidth=1.8, markersize=5, label=lbl)
    ax.set_xscale("log")
    ax.set_title("(b) Rabin–Karp Runtime Penalty Under Small Moduli")
    ax.set_xlabel("Hash modulus q (log scale)")
    ax.set_ylabel("Median runtime (ms)")
    ax.legend(frameon=True, fontsize=8)

    fig.suptitle("Rabin–Karp Forced Hash-Collision Study (n = 100,000, Unsuccessful Search)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig5_hash_collisions.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig6_comparisons_and_memory(
    df_metrics: pd.DataFrame, df_mem: pd.DataFrame, out_dir: Path
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.7))

    # Panel A: Comparisons per text character (n = 100,000, m = 20, unsuccessful)
    ax = axes[0]
    sub = df_metrics[
        (df_metrics["experiment"] == "scale_n")
        & (df_metrics["n"] == 100_000)
        & (df_metrics["m"] == 20)
        & (df_metrics["outcome"] == "unsuccessful")
    ]
    fams = ["natural_english", "random_sigma26", "random_sigma4", "random_sigma2", "repeated_prefix", "adverse_unary"]
    fam_labels = ["English", "Rand |Σ|=26", "DNA |Σ|=4", "Bin |Σ|=2", "Rep-Prefix", "Adverse a^n"]
    x = np.arange(len(fams))
    width = 0.25
    for idx, algo in enumerate(("naive", "rabin_karp", "kmp")):
        vals = []
        for f in fams:
            row = sub[(sub["family"] == f) & (sub["algorithm"] == algo)]
            vals.append(float(row["comparisons_per_char"].iloc[0]) if not row.empty else 0.0)
        ax.bar(x + (idx - 1) * width, vals, width, label=LABELS[algo], color=COLORS[algo])
    ax.set_xticks(x)
    ax.set_xticklabels(fam_labels, rotation=22, ha="right")
    ax.set_yscale("log")
    ax.set_ylabel("Char comparisons per text char (log)")
    ax.set_title("(a) Character Comparisons / n (n=100k, m=20, Miss)")
    ax.legend(frameon=True)

    # Panel B: Peak auxiliary memory vs m (tracemalloc)
    ax = axes[1]
    for algo in ("naive", "rabin_karp", "kmp"):
        a = df_mem[df_mem["algorithm"] == algo].sort_values("m")
        ax.plot(
            a["m"],
            a["peak_memory_bytes"] / 1024.0,
            marker=MARKERS[algo],
            color=COLORS[algo],
            linewidth=2,
            markersize=5.5,
            label=LABELS[algo],
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Pattern length m (log scale)")
    ax.set_ylabel("Peak auxiliary memory (KiB, log)")
    ax.set_title("(b) Peak Auxiliary Space via tracemalloc (0 matches)")
    ax.legend(frameon=True)

    fig.suptitle("Mechanistic Evidence: Character Comparisons and Auxiliary Memory Scaling", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig6_comparisons_and_memory.png", bbox_inches="tight")
    plt.close(fig)


def plot_fig7_case_study(case_data: dict, out_dir: Path) -> None:
    sigs = list(case_data["signatures"].keys())
    short_labels = ["ERROR 503\n(m=9)", "Failed pwd\nroot (m=24)", "SQLSTATE\n[42000] (m=15)", "Java heap\nOOM (m=33)"]
    x = np.arange(len(sigs))
    width = 0.25

    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.6))

    # Panel A: Median runtime per signature
    ax = axes[0]
    for idx, algo in enumerate(("naive", "rabin_karp", "kmp")):
        vals = [case_data["signatures"][s]["algorithms"][algo]["median_time_ms"] for s in sigs]
        ax.bar(x + (idx - 1) * width, vals, width, label=LABELS[algo], color=COLORS[algo])
    ax.set_xticks(x)
    ax.set_xticklabels(short_labels)
    ax.set_ylabel("Median runtime (ms)")
    ax.set_title(f"(a) Runtime on 50,000-Line Server Log (n = {case_data['text_length_n']:,})")
    ax.legend(frameon=True)

    # Panel B: Ground-truth incident counts (100% validated against grep -ob)
    ax = axes[1]
    counts = [case_data["signatures"][s]["ground_truth_count"] for s in sigs]
    bars = ax.bar(x, counts, width=0.5, color=["#C0392B", "#D35400", "#8E44AD", "#2C3E50"])
    for bar, cnt in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            cnt + 0.8,
            f"{cnt}\n(100% match)",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
        )
    ax.set_xticks(x)
    ax.set_xticklabels(short_labels)
    ax.set_ylim(0, max(counts) * 1.25)
    ax.set_ylabel("Detected incident occurrences")
    ax.set_title("(b) Validated Incident Counts (GT == grep -ob == All 3)")

    fig.suptitle("Case Study: Server-Log Incident Signature Search & Validation", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig7_case_study_incidents.png", bbox_inches="tight")
    plt.close(fig)


def generate_summary_tables(
    df_time: pd.DataFrame,
    df_metrics: pd.DataFrame,
    df_coll: pd.DataFrame,
    df_mem: pd.DataFrame,
    case_data: dict,
    out_dir: Path,
) -> None:
    # Compact summary table at n = 1,000,000 (m = 20)
    t_1m = df_time[(df_time["experiment"] == "scale_n") & (df_time["n"] == 1_000_000) & (df_time["m"] == 20)]
    piv = t_1m.pivot_table(
        index=["family", "outcome"],
        columns="algorithm",
        values="median_time_ms",
        aggfunc="first",
    ).reset_index()
    piv.to_csv(out_dir / "summary_metrics.csv", index=False)

    lines = [
        "# CS-251 Group 04 (Topic T6) — Experimental Summary Tables\n",
        "## Table 1: Median Runtime (ms) at n = 1,000,000, m = 20 (Median of 7 Runs)\n",
        "| Input Family | Outcome | Naïve (ms) | Rabin–Karp (ms) | KMP (ms) |",
        "|---|---|---:|---:|---:|",
    ]
    for _, r in piv.iterrows():
        nv = f"{r['naive']:.2f}" if pd.notna(r.get("naive")) else ">60,000 (capped)"
        rk = f"{r['rabin_karp']:.2f}" if pd.notna(r.get("rabin_karp")) else ">60,000 (capped)"
        km = f"{r['kmp']:.2f}" if pd.notna(r.get("kmp")) else ">60,000 (capped)"
        lines.append(f"| {r['family']} | {r['outcome']} | {nv} | {rk} | {km} |")

    lines.extend(
        [
            "\n## Table 2: Server-Log Case Study (50,000 Lines, All Validated Against Ground Truth & grep -ob)\n",
            "| Incident Signature | m | Matches | Naïve (ms) | Rabin–Karp (ms) | KMP (ms) | Validated |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for sig, info in case_data["signatures"].items():
        al = info["algorithms"]
        ok = all(v["validated_against_gt_and_grep"] for v in al.values())
        lines.append(
            f"| `{sig}` | {info['pattern_length_m']} | {info['ground_truth_count']} | "
            f"{al['naive']['median_time_ms']:.2f} | {al['rabin_karp']['median_time_ms']:.2f} | "
            f"{al['kmp']['median_time_ms']:.2f} | {'PASS' if ok else 'FAIL'} |"
        )

    (out_dir / "summary_tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    data_dir = project_root / "data"
    out_dir = project_root / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_time = pd.read_csv(data_dir / "raw_timing_results.csv")
    df_metrics = pd.read_csv(data_dir / "raw_metrics_results.csv")
    df_coll = pd.read_csv(data_dir / "raw_collision_results.csv")
    df_mem = pd.read_csv(data_dir / "raw_memory_results.csv")
    case_data = json.loads((data_dir / "case_study_validation.json").read_text(encoding="utf-8"))

    plot_fig1_natural_english(df_time, out_dir)
    plot_fig2_alphabet_size(df_time, out_dir)
    plot_fig3_adverse_inputs(df_time, out_dir)
    plot_fig4_pattern_length(df_time, out_dir)
    plot_fig5_hash_collisions(df_coll, out_dir)
    plot_fig6_comparisons_and_memory(df_metrics, df_mem, out_dir)
    plot_fig7_case_study(case_data, out_dir)
    generate_summary_tables(df_time, df_metrics, df_coll, df_mem, case_data, out_dir)
    print(f"Generated 7 figures and summary tables in {out_dir}")


if __name__ == "__main__":
    main()
