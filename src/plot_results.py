"""Render the four main figures from the recorded factorial experiment."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    """Read exported CSV rows by column name."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    """Render figures from the recorded traces and summaries."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    parser.add_argument("--figures-dir", type=Path, default=ROOT / "figures")
    args = parser.parse_args()
    tracks = read_csv(args.results_dir / "simulation_results.csv")
    summary = read_csv(args.results_dir / "summary.csv")
    args.figures_dir.mkdir(parents=True, exist_ok=True)
    lookup = {(r["scenario"], int(r["age_years"]), float(r["par"])): r for r in summary}
    traces = {}
    for row in tracks:
        key = (row["scenario"], int(row["age_years"]), float(row["par"]))
        traces.setdefault(key, []).append(row)
    for rows in traces.values():
        rows.sort(key=lambda row: float(row["minute"]))
    cases = [
        "sun_then_shade",
        "shade_then_sun",
        "alternate_15",
        "alternate_5",
        "all_sun",
        "all_shade",
    ]
    expected_keys = {
        (case, age, par) for case in cases for age in (25, 70) for par in (1.2, 2.0)
    }
    if set(lookup) != expected_keys or set(traces) != expected_keys:
        raise ValueError("Expected six cases and four matching age/PAR profiles.")
    labels = dict(
        zip(
            cases,
            [
                "Sun first",
                "Shade first",
                "15-min alternation",
                "5-min alternation",
                "All sun",
                "All shade",
            ],
            strict=True,
        )
    )
    palette = ["#9b3f22", "#147b75", "#7c4d9e", "#184f7b", "#9c701a", "#656a75"]
    colors = dict(zip(cases, palette, strict=True))
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 100,
            "axes.titleweight": "bold",
        }
    )

    def save(fig, name: str) -> None:
        fig.savefig(
            args.figures_dir / f"{name}.png",
            dpi=135,
            bbox_inches="tight",
            facecolor="white",
        )
        plt.close(fig)

    def values(rows, key):
        return np.array([float(row[key]) for row in rows])

    def core_delta(rows):
        core = values(rows, "head_core_c")
        return core - core[0]

    def metric(key, *names):
        row = lookup[key]
        for name in names:
            if name in row:
                return float(row[name])
        raises = ", ".join(names)
        raise KeyError(raises)

    def peak(key):
        return metric(key, "peak_head_core_delta_c")

    def end(key):
        return metric(key, "final_head_core_delta_c")

    fig, axs = plt.subplots(6, 1, figsize=(9, 6.1), sharex=True, layout="constrained")
    for ax, case in zip(axs, cases):
        exposure = [
            row for row in traces[(case, 25, 1.2)] if 0 < float(row["minute"]) <= 60
        ]
        mrt = values(exposure, "mrt_c")
        ax.stairs(
            mrt,
            [0, *values(exposure, "minute")],
            color=colors[case],
            linewidth=2,
            baseline=None,
        )
        ax.set(ylim=(34, 66), yticks=[40, 60], xlim=(0, 60))
        ax.set_ylabel(
            labels[case], fontsize=9, rotation=0, ha="right", va="center", labelpad=12
        )
        ax.grid(axis="x", color="#dddddd", linewidth=0.6)
    axs[-1].set(xlabel="Exposure time (min)", xticks=range(0, 61, 5))
    fig.suptitle("Exposure schedules | Mean radiant temperature (°C)")
    save(fig, "exposure_sequences")

    fig, axs = plt.subplots(
        2, 2, sharex=True, sharey=True, figsize=(10, 6.6), layout="constrained"
    )
    for ax, (age, par) in zip(axs.flat, [(25, 1.2), (25, 2.0), (70, 1.2), (70, 2.0)]):
        for case in cases:
            rows = traces[(case, age, par)]
            ax.plot(
                values(rows, "minute"),
                core_delta(rows),
                label=labels[case],
                color=colors[case],
                linestyle="--" if case in cases[4:] else "-",
            )
        ax.axvspan(60, 80, color="#d5e9e7", alpha=0.65, linewidth=0)
        ax.axvline(60, color="#546465", linewidth=0.8)
        ax.set(title=f"Age {age} | PAR {par:.1f}", xlim=(0, 80))
        ax.grid(axis="y", alpha=0.25)
    fig.supxlabel("Time since exposure began (min); shaded band = common recovery")
    fig.supylabel("Head-core node rise from baseline (°C)")
    fig.suptitle("Dynamic head-core response across four model profiles")
    handles, legend = axs[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        legend,
        loc="outside upper center",
        ncols=3,
        frameon=False,
        bbox_to_anchor=(0.5, 1.08),
    )
    save(fig, "core_temperature")

    fig, axs = plt.subplots(
        2, 2, sharex=True, sharey=True, figsize=(10, 7), layout="constrained"
    )
    for ax, (age, par) in zip(axs.flat, [(25, 1.2), (25, 2.0), (70, 1.2), (70, 2.0)]):
        for case in cases[:2]:
            rows = traces[(case, age, par)]
            for node, style in (("head", "-"), ("pelvis", "--")):
                ax.plot(
                    values(rows, "minute"),
                    values(rows, f"{node}_core_delta_c"),
                    color=colors[case],
                    linestyle=style,
                    label=f"{labels[case]} | {node}",
                )
        ax.axvspan(60, 80, color="#d5e9e7", alpha=0.65)
        ax.set(title=f"Age {age} | PAR {par:.1f}", xlim=(0, 80))
    fig.supxlabel("Time since exposure began (min)")
    fig.supylabel("Node temperature change from baseline (°C)")
    handles, legend = axs[0, 0].get_legend_handles_labels()
    fig.legend(handles, legend, loc="outside upper center", ncols=2, frameon=False)
    save(fig, "core_node_comparison")

    fig, axs = plt.subplots(1, 2, figsize=(10.3, 4.8), layout="constrained")
    profiles = [(25, 1.2), (25, 2.0), (70, 1.2), (70, 2.0)]
    grids = [
        np.array([[fn((case, *profile)) for profile in profiles] for case in cases])
        for fn in (peak, end)
    ]
    bounds = (
        min(0, min(grid.min() for grid in grids)),
        max(grid.max() for grid in grids),
    )
    for ax, grid, title in zip(
        axs, grids, ("Peak rise: minutes 0–60", "Rise at minute 60")
    ):
        heat = ax.imshow(
            grid, cmap="YlGnBu", aspect="auto", vmin=bounds[0], vmax=bounds[1]
        )
        ax.set(
            xticks=range(4),
            xticklabels=[f"{a} y\nPAR {p:.1f}" for a, p in profiles],
            yticks=range(6),
            yticklabels=[labels[c] for c in cases],
            title=title,
        )
        for i in range(6):
            for j in range(4):
                fg = "white" if heat.norm(grid[i, j]) > 0.57 else "#182631"
                ax.text(j, i, f"{grid[i, j]:.2f}", color=fg, ha="center", va="center")
    fig.colorbar(heat, ax=axs, label="Head-core node rise from baseline (°C)")
    fig.suptitle("Age and activity contrasts within the JOS-3 model")
    save(fig, "age_activity_effects")

    fig, axs = plt.subplots(
        2, 2, sharex=True, sharey=True, figsize=(9.5, 6.4), layout="constrained"
    )
    for ax, (age, par) in zip(axs.flat, profiles):
        for i, case in enumerate(cases):
            key = (case, age, par)
            ax.scatter(
                metric(key, "mean_utci_c", "exposure_mean_utci_c"),
                peak(key),
                color=colors[case],
                s=55,
                edgecolors="white",
                linewidths=0.7,
                zorder=3 + i,
                marker=["o", "s", "^", "D", "P", "X"][i],
                label=labels[case],
            )
        ax.set_title(f"Age {age} | PAR {par:.1f}")
        ax.grid(alpha=0.3)
    fig.supxlabel("Mean environmental UTCI during exposure (°C)")
    fig.supylabel("Peak modelled head-core rise during exposure (°C)")
    handles, legend = axs[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        legend,
        loc="outside upper center",
        ncols=3,
        frameon=False,
        bbox_to_anchor=(0.5, 1.08),
    )
    fig.suptitle("Same average UTCI, different modelled physiological peaks")
    save(fig, "utci_comparison")
    print(f"Saved four figures to {args.figures_dir}")


if __name__ == "__main__":
    main()
