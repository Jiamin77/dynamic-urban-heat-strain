#!/usr/bin/env python3
"""Reproduce the public pythermalcomfort 4.8.1 transient JOS-3 example.

This is an independent implementation of the upstream protocol. Its error
metrics are local additions, not values reported in the upstream example.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from pythermalcomfort.models import JOS3

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_COMMIT = "a0e7ae2a9a0178f24b33fdd75f06f27e9f00ba76"
REFERENCE_URL = (
    "https://raw.githubusercontent.com/pythermalcomfort/pythermalcomfort/"
    f"{UPSTREAM_COMMIT}/examples/jos3_output_example/"
    "human_subject_experiment_dataset_Stolwijk1966.csv"
)
REFERENCE_SHA256 = "db8bc14895384518003f1f77fbd05dfc62c99f504bbb866a188539bffe37b7b0"
CLO = np.array([0, 0, 0, 0.3, 0.3, 0, 0, 0, 0, 0, 0, 0.3, 0.3, 0, 0.3, 0.3, 0])
EXPOSURE_START, EXPOSURE_END, RECORD_END = 60, 180, 240


@dataclass(frozen=True)
class Protocol:
    condition: str
    reference_case: str
    subjects: tuple[tuple[float, float, int], ...]
    operative_temperature_c: tuple[float, float, float, float]
    relative_humidity_pct: tuple[float, float, float, float]


PROTOCOLS = (
    Protocol(
        "hot",
        "A-FIG.6",
        ((1.95, 88.6, 25), (1.84, 76.1, 22), (1.75, 110.0, 23)),
        (28.0, 28.0, 42.5, 28.1),
        (40.0, 37.0, 34.0, 37.0),
    ),
    Protocol(
        "cold",
        "B-FIG.2",
        ((1.91, 77.2, 25), (1.91, 84.5, 26), (1.88, 92.7, 22)),
        (28.0, 28.0, 18.0, 28.0),
        (40.0, 40.0, 40.0, 40.0),
    ),
)


def simulate(p: Protocol) -> dict[str, np.ndarray]:
    """Average the three individual model series, then return minutes 0–240."""
    skin_series, pelvis_series = [], []
    for height_m, mass_kg, age_years in p.subjects:
        model = JOS3(height=height_m, weight=mass_kg, age=age_years)
        model.clo = CLO.copy()
        model.par = 1.2
        model.posture = "sitting"
        for index, (count, seconds) in enumerate(
            ((10, 600), (60, 60), (120, 60), (60, 60))
        ):
            model.to = p.operative_temperature_c[index]
            model.rh = p.relative_humidity_pct[index]
            model.simulate(count, dtime=seconds)
        output = model.results()
        # Initial state is row 0; row 10 is the end of preconditioning.
        skin_series.append(np.asarray(output.t_skin_mean[10:], dtype=float))
        pelvis_series.append(np.asarray(output.t_core.pelvis[10:], dtype=float))
    current = {
        "pelvis_core_vs_rectal": np.mean(pelvis_series, axis=0),
        "mean_skin": np.mean(skin_series, axis=0),
    }
    if any(
        x.shape != (RECORD_END + 1,) or not np.isfinite(x).all()
        for x in current.values()
    ):
        raise ValueError(f"Unexpected JOS-3 output for {p.condition}")
    return current


def read_reference(location: Path | None) -> list[dict[str, str]]:
    """Read and verify the digitised chamber reference."""
    if location is None:
        with urlopen(REFERENCE_URL, timeout=45) as response:
            data = response.read(1_000_000)
    else:
        data = location.read_bytes()
    if hashlib.sha256(data).hexdigest() != REFERENCE_SHA256:
        raise ValueError("Reference CSV checksum differs from the pinned upstream file")
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def write_csv(destination: Path, headers: tuple[str, ...], rows: list[tuple]) -> None:
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def run(output_dir: Path, reference_path: Path | None) -> None:
    """Compare the chamber simulations with reference data."""
    if version("pythermalcomfort") != "4.8.1":
        raise RuntimeError("This benchmark requires pythermalcomfort 4.8.1.")
    reference = read_reference(reference_path)
    metrics, predictions = [], []
    for condition in PROTOCOLS:
        prediction = simulate(condition)
        matched = [
            row for row in reference if row["Condition"] == condition.reference_case
        ]
        sample_minutes = np.array([int(row["Time"]) for row in matched])
        if not np.array_equal(sample_minutes, np.arange(0, RECORD_END + 1, 5)):
            raise ValueError(
                f"Unexpected reference time grid for {condition.reference_case}"
            )
        for quantity, observed_field in (
            ("pelvis_core_vs_rectal", "Tre"),
            ("mean_skin", "Tsk"),
        ):
            observations = np.array([float(row[observed_field]) for row in matched])
            residual = prediction[quantity][sample_minutes] - observations
            metrics.append(
                (
                    condition.condition,
                    condition.reference_case,
                    quantity,
                    len(residual),
                    f"{np.sqrt(np.mean(residual**2)):.8f}",
                    f"{np.mean(np.abs(residual)):.8f}",
                    f"{np.mean(residual):.8f}",
                )
            )
        for minute in range(RECORD_END + 1):
            # Integer timestamps label the endpoint of the preceding interval.
            index = (
                0
                if minute == 0
                else 1
                if minute <= EXPOSURE_START
                else 2
                if minute <= EXPOSURE_END
                else 3
            )
            predictions.append(
                (
                    condition.condition,
                    minute,
                    ("precondition_end", "baseline", "challenge", "recovery")[index],
                    condition.operative_temperature_c[index],
                    condition.relative_humidity_pct[index],
                    f"{prediction['pelvis_core_vs_rectal'][minute]:.10f}",
                    f"{prediction['mean_skin'][minute]:.10f}",
                )
            )
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(
        output_dir / "benchmark_metrics.csv",
        (
            "condition",
            "reference_case",
            "quantity",
            "n_matched_minutes",
            "rmse_c",
            "mae_c",
            "bias_model_minus_measured_c",
        ),
        metrics,
    )
    write_csv(
        output_dir / "benchmark_predictions.csv",
        (
            "condition",
            "minute",
            "phase_at_interval_end",
            "operative_temp_c",
            "rh_pct",
            "pelvis_core_c",
            "mean_skin_c",
        ),
        predictions,
    )
    print(
        f"JOS-3 benchmark: {len(predictions)} modeled rows, {len(metrics)} error summaries."
    )
    for condition, _, quantity, n, rmse, _, _ in metrics:
        print(
            f"{condition} / {quantity}: RMSE {float(rmse):.3f} °C ({n} matched timestamps)"
        )


def main() -> None:
    """Run the benchmark from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reference-csv",
        type=Path,
        help="Use a local copy of the checksum-pinned upstream CSV.",
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    run(args.output_dir, args.reference_csv)


if __name__ == "__main__":
    main()
