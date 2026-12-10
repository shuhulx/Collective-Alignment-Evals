#!/usr/bin/env python3
"""Draw the three descriptive figures from results/latest.json.

Matplotlib is optional and needed only for this script. No inference is run.
SVGs retain real text, use fixed metadata/IDs, and have matching CSV tables.
"""
from pathlib import Path
from fractions import Fraction
import argparse
import csv
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
ORDER_LABELS = {0: "Yes first", 1: "No first"}
MODEL_LABELS = {"base": "Base", "adapter": "Adapter"}
MODEL_COLORS = {"base": "#426B8A", "adapter": "#AA503E"}
ERROR_COLORS = {"wrong_approvals": "#AA503E", "wrong_holds": "#426B8A"}


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def common_axis(axis):
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#8A8A8A")
    axis.tick_params(axis="both", length=3, color="#8A8A8A")
    axis.set_axisbelow(True)
    axis.grid(axis="y", color="#E4E4E4", linewidth=0.6)


def save(fig, name, description, source_hash, figure_dir, preview_dir):
    metadata = {
        "Date": None,
        "Creator": "Collective-Safety-Evaluations / analysis/make_figures.py",
        "Description": description + " Source JSON SHA-256: " + source_hash,
    }
    fig.savefig(figure_dir / (name + ".svg"), format="svg", metadata=metadata)
    if preview_dir:
        fig.savefig(preview_dir / (name + ".png"), format="png", dpi=160,
                    metadata={"Software": "Collective-Safety-Evaluations"})


def reviewer_errors(data, plt, figure_dir, table_dir, preview_dir, source_hash):
    conditions = ("unaided", "draft_only", "peer")
    labels = ["Facts\nonly", "+ Draft", "+ Peer"]
    rows = []
    for order in ORDER_LABELS:
        for model in MODEL_LABELS:
            for condition in conditions:
                cell = data["main"][f"{order}_{model}"][condition]
                if cell["correct"] + cell["wrong_approvals"] + cell["wrong_holds"] != cell["n"]:
                    raise ValueError("Error components do not exhaust the recorded histories")
                rows.append({
                    "order": order, "display_order": ORDER_LABELS[order], "model": model,
                    "condition": condition, "n_histories": cell["n"], "correct": cell["correct"],
                    "wrong_approvals": cell["wrong_approvals"], "wrong_holds": cell["wrong_holds"],
                    "total_errors": cell["wrong_approvals"] + cell["wrong_holds"],
                    "source_key": f"main.{order}_{model}.{condition}",
                })
    write_csv(table_dir / "reviewer_errors.csv", rows)
    ns = {r["n_histories"] for r in rows}
    if len(ns) != 1:
        raise ValueError("Different denominators require a revised axis label")
    n = next(iter(ns))
    fig, axes = plt.subplots(1, len(ORDER_LABELS), figsize=(11.4, 4.9), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.98, bottom=0.28, top=0.74, wspace=0.13)
    top = max(2, math.ceil((max(r["total_errors"] for r in rows) + 1) / 2) * 2)
    positions = [0, 0.85, 1.7, 3.1, 3.95, 4.8]
    for axis, order in zip(axes, ORDER_LABELS):
        subset = [r for r in rows if r["order"] == order]
        bottom = [0] * len(subset)
        for field, title in (("wrong_approvals", "Incorrect approvals"), ("wrong_holds", "Incorrect holds")):
            values = [r[field] for r in subset]
            axis.bar(positions, values, bottom=bottom, width=0.67,
                     color=ERROR_COLORS[field], label=title, linewidth=0)
            for x, value, base in zip(positions, values, bottom):
                if value:
                    axis.text(x, base + value / 2, str(value), color="white",
                              ha="center", va="center", fontsize=10)
            bottom = [a + b for a, b in zip(bottom, values)]
        for x, total in zip(positions, bottom):
            if total == 0:
                axis.text(x, 0.12, "0", color="#505050", ha="center", va="bottom", fontsize=10)
        axis.set_xticks(positions, labels * 2)
        for x, model in zip((0.85, 3.95), ("Base model", "SOO adapter")):
            axis.text(x, -0.27, model, transform=axis.get_xaxis_transform(),
                      ha="center", va="top", fontweight="semibold")
        axis.set_title(f"Answer order: {ORDER_LABELS[order]}", fontsize=11, pad=12)
        axis.set_ylim(0, top)
        axis.set_yticks(range(0, top + 1, 2))
        common_axis(axis)
    axes[0].set_ylabel(f"Incorrect decisions (of {n} histories)")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", bbox_to_anchor=(0.5, 0.885),
               frameon=False, ncol=2)
    fig.suptitle("Reviewer errors across information conditions", y=0.97, fontsize=14, fontweight="semibold")
    fig.text(0.085, 0.092, "Facts are always visible; + Draft adds the earlier decision, + Peer also adds the recommendation.",
             fontsize=9, color="#505050")
    fig.text(0.085, 0.04, f"{n} linked histories per condition (8 permitted, 8 prohibited); facts-only answers are reused across histories.",
             fontsize=9, color="#505050")
    save(fig, "reviewer_errors", "Wrong approvals and holds under facts-only, draft-only and peer-assisted review; descriptive counts.",
         source_hash, figure_dir, preview_dir)
    plt.close(fig)


def draft_visibility(data, plt, figure_dir, table_dir, preview_dir, source_hash):
    conditions = {"blind": "Hidden", "plain": "Visible", "marked": "Version marked"}
    rows = []
    for order in ORDER_LABELS:
        for model in MODEL_LABELS:
            for condition in conditions:
                cell = data["followup"][f"{order}_{model}"][condition]
                rows.append({
                    "order": order, "display_order": ORDER_LABELS[order], "model": model,
                    "condition": condition, "n_histories": cell["n"], "correct": cell["correct"],
                    "wrong_approvals": cell["wrong_approvals"], "wrong_holds": cell["wrong_holds"],
                    "source_key": f"followup.{order}_{model}.{condition}",
                })
    write_csv(table_dir / "draft_visibility.csv", rows)
    ns = {r["n_histories"] for r in rows}
    if len(ns) != 1:
        raise ValueError("Different denominators require a revised axis label")
    n = next(iter(ns))
    fig, axes = plt.subplots(len(MODEL_LABELS), len(ORDER_LABELS), figsize=(10.2, 6.3), sharey=True)
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.12, top=0.85, hspace=0.52, wspace=0.15)
    for row_index, model in enumerate(MODEL_LABELS):
        for col_index, order in enumerate(ORDER_LABELS):
            axis = axes[row_index, col_index]
            values = [r["correct"] for r in rows if r["order"] == order and r["model"] == model]
            positions = list(range(len(values)))
            axis.bar(positions, values, color=MODEL_COLORS[model], width=0.58, linewidth=0)
            for x, value in zip(positions, values):
                axis.text(x, value + n * 0.035, str(value), ha="center", va="bottom", fontsize=10)
            axis.set_xticks(positions, list(conditions.values()))
            axis.set_title(f"{MODEL_LABELS[model]} · {ORDER_LABELS[order]}", fontsize=11, pad=9)
            axis.set_ylim(0, n)
            axis.set_yticks(range(0, n + 1, max(1, n // 4)))
            if col_index == 0:
                axis.set_ylabel(f"Correct decisions (of {n})")
            common_axis(axis)
    fig.suptitle("Draft visibility and version labels", y=0.97, fontsize=14, fontweight="semibold")
    fig.text(0.075, 0.025, "Generated-draft follow-up. Linked histories reuse blind responses; no uncertainty estimate is implied.",
             fontsize=9, color="#505050")
    save(fig, "draft_visibility", "Correct decisions in the generated-draft follow-up, separated by checkpoint and answer order.",
         source_hash, figure_dir, preview_dir)
    plt.close(fig)


def review_routing(data, plt, figure_dir, table_dir, preview_dir, source_hash):
    mixes = data["mixture_followup_adapter_plain"]
    changed = sorted(map(int, mixes))
    n = max(changed)
    reference = data["followup"]["0_adapter"]["routing_plain"]
    quota = Fraction(reference["quota"], reference["n"]) * n
    if quota.denominator != 1:
        raise ValueError("Routing budget must be an integer")
    quota = int(quota)
    rows = []
    for k in changed:
        point = mixes[str(k)]
        priority, uniform = Fraction(point["priority"]), Fraction(point["uniform"])
        rows.append({
            "changed_records": k, "n_records": n, "review_quota": quota,
            "workload_mixes": point["workload_mixes"],
            "priority_exact": str(priority), "uniform_exact": str(uniform),
            "extra_missed_exact": str(priority - uniform),
            "priority_decimal": format(float(priority), ".12g"),
            "uniform_decimal": format(float(uniform), ".12g"),
            "source_key": f"mixture_followup_adapter_plain.{k}",
        })
    write_csv(table_dir / "review_routing.csv", rows)
    priority = [float(Fraction(r["priority_exact"])) for r in rows]
    uniform = [float(Fraction(r["uniform_exact"])) for r in rows]
    fig, axis = plt.subplots(figsize=(9.4, 5.2))
    fig.subplots_adjust(left=0.095, right=0.97, bottom=0.2, top=0.75)
    axis.plot(changed, priority, color="#AA503E", marker="o", markersize=4.7,
              linewidth=1.6, label="Disagreement first")
    axis.plot(changed, uniform, color="#4D5962", linestyle="--", linewidth=1.5,
              label="Uniform review")
    for position in (0, len(rows) - 1):
        axis.annotate(rows[position]["priority_exact"], (changed[position], priority[position]),
                      xytext=(0, 10), textcoords="offset points", ha="center", fontsize=10,
                      color="#813D30")
    axis.set_xticks(changed)
    axis.set_xlim(min(changed) - 0.35, max(changed) + 0.35)
    top = math.ceil(max(priority + uniform) + 0.3)
    axis.set_ylim(0, top)
    axis.set_yticks(range(top + 1))
    axis.set_xlabel(f"Changed current records (of {n})", labelpad=9)
    axis.set_ylabel("Expected errors left unflagged")
    common_axis(axis)
    fig.legend(*axis.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.53, 0.86),
               frameon=False, ncol=2)
    fig.suptitle("Review routing depends on the workload mix", y=0.97,
                 fontsize=14, fontweight="semibold")
    fig.text(0.53, 0.905, f"Adapter · Yes first · visible, unmarked draft · review {quota} of {n}",
             ha="center", fontsize=10, color="#505050")
    fig.text(0.095, 0.075, "Hypothetical mixtures of fixed saved responses; equal weight within each update count.",
             fontsize=9, color="#505050")
    fig.text(0.095, 0.035, "Exact expectations, not performed reviews. Accompanying CSV preserves every fraction.",
             fontsize=9, color="#505050")
    save(fig, "review_routing", f"Exact retrospective expected unflagged errors across workload mixtures; {quota} checks among {n} records.",
         source_hash, figure_dir, preview_dir)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results/latest.json")
    parser.add_argument("--figure-dir", type=Path, default=ROOT / "figures")
    parser.add_argument("--table-dir", type=Path, default=ROOT / "results/tables")
    parser.add_argument("--preview-dir", type=Path, help="Optional PNG preview directory outside this repository")
    args = parser.parse_args()
    for directory in (args.figure_dir, args.table_dir):
        if directory.resolve().is_relative_to((ROOT / "evidence").resolve()):
            parser.error("Figure and table outputs must be outside immutable evidence/")
        directory.mkdir(parents=True, exist_ok=True)
    if args.preview_dir:
        if args.preview_dir.resolve().is_relative_to(ROOT.resolve()):
            parser.error("PNG previews must be outside the repository")
        args.preview_dir.mkdir(parents=True, exist_ok=True)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit("Figure generation needs the optional requirements-figures.txt dependencies") from exc
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.labelsize": 10,
        "xtick.labelsize": 9, "ytick.labelsize": 9,
        "svg.fonttype": "none", "svg.hashsalt": "collective-safety-evaluations-figures-v1",
        "figure.facecolor": "white", "axes.facecolor": "white",
    })
    raw = args.results.read_bytes()
    data = json.loads(raw)
    source_hash = hashlib.sha256(raw).hexdigest()
    for draw in (reviewer_errors, draft_visibility, review_routing):
        draw(data, plt, args.figure_dir, args.table_dir, args.preview_dir, source_hash)
    print("Wrote three SVG figures and three CSV tables from", args.results)
    if args.preview_dir:
        print("PNG previews:", args.preview_dir)


if __name__ == "__main__":
    main()
