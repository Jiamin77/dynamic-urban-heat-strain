"""Run a controlled 6 × 2 × 2 synthetic outdoor JOS-3 experiment."""

from argparse import ArgumentParser
from csv import DictWriter
from dataclasses import dataclass, replace
from itertools import combinations, pairwise
from math import fsum
from pathlib import Path
from statistics import mean

from pythermalcomfort.models import JOS3

from src.calculate_utci import calculate_utci
from src.generate_scenarios import PROFILES, input_rows, profile_rows, schedules


@dataclass(frozen=True)
class Config:
    step_s: int = 10
    duration_min: int = 60
    recovery_min: int = 20
    warmup_min: int = 30
    warmup_temp_c: float = 26.0
    sun_mrt_c: float = 60.0
    shade_mrt_c: float = 40.0
    wind_10m_m_s: float = 1.0


EXT = (35.0, 50.0, 1.0)
NEUTRAL_RH = 50.0
NEUTRAL_WIND = 0.2


def run_case(scenario, age, par, cfg):
    """Simulate continuous exposure and recovery for one profile."""
    if cfg.step_s <= 0 or 60 % cfg.step_s:
        raise ValueError(
            "Integration timestep must be a positive divisor of 60 seconds."
        )
    if cfg.warmup_min < 0 or cfg.recovery_min < 1:
        raise ValueError(
            "Warmup must be nonnegative and recovery must be at least one minute."
        )
    states = schedules(cfg.duration_min)[scenario]
    model = JOS3(height=1.7, weight=70, fat=22, age=age, sex="male")
    model.clo = 0.5
    head = model.body_names.index("head")
    pelvis = model.body_names.index("pelvis")
    steps_per_min = 60 // cfg.step_s

    def apply(ta, mrt, rh, v, posture, active_par):
        model.tdb, model.tr, model.rh = ta, mrt, rh
        model.v, model.posture, model.par = v, posture, active_par

    apply(
        cfg.warmup_temp_c, cfg.warmup_temp_c, NEUTRAL_RH, NEUTRAL_WIND, "sitting", 1.2
    )
    model.simulate(times=cfg.warmup_min * steps_per_min, dtime=cfg.step_s, output=False)
    base = float(model.t_core[head])
    pelvis_baseline = float(model.t_core[pelvis])

    def sample(minute, phase, state, ta, mrt, rh, velocity, wind, active_par):
        core = float(model.t_core[head])
        pelvis_core = float(model.t_core[pelvis])
        return {
            "scenario": scenario,
            "age_years": age,
            "par": par,
            "minute": minute,
            "phase": phase,
            "state": state,
            "actual_par": active_par,
            "ta_c": ta,
            "mrt_c": mrt,
            "rh_pct": rh,
            "air_speed_m_s": velocity,
            "wind_10m_m_s": wind,
            "utci_c": calculate_utci(ta, mrt, rh, wind) if wind is not None else None,
            "head_core_c": core,
            "head_core_delta_c": core - base,
            "pelvis_core_c": pelvis_core,
            "pelvis_core_delta_c": pelvis_core - pelvis_baseline,
            "mean_skin_c": float(model.t_skin_mean),
            "interval_water_loss_g": 0.0,
            "cumulative_water_loss_g": 0.0,
        }

    rows = [
        sample(
            0,
            "baseline",
            "warmup_end",
            cfg.warmup_temp_c,
            cfg.warmup_temp_c,
            NEUTRAL_RH,
            NEUTRAL_WIND,
            None,
            1.2,
        )
    ]
    for minute, state in enumerate(
        (*states, *("recovery",) * cfg.recovery_min), start=1
    ):
        if state == "recovery":
            env = (26.0, 26.0, NEUTRAL_RH, NEUTRAL_WIND)
            posture, active_par, wind, phase = "sitting", 1.2, None, "recovery"
        else:
            env = (
                EXT[0],
                cfg.sun_mrt_c if state == "sun" else cfg.shade_mrt_c,
                EXT[1],
                EXT[2],
            )
            posture = "sitting" if par == 1.2 else "standing"
            active_par, wind, phase = par, cfg.wind_10m_m_s, "exposure"
        apply(*env, posture, active_par)
        model.simulate(times=steps_per_min, dtime=cfg.step_s)
        rows.append(sample(minute, phase, state, *env, wind, active_par))
    rates = model.results().weight_loss_by_evap_and_res[1:]
    if len(rates) != (len(rows) - 1) * steps_per_min:
        raise RuntimeError("Unexpected JOS-3 water-loss output length.")
    cumulative = 0.0
    for i, row in enumerate(rows[1:]):
        grams = fsum(
            float(rate) * cfg.step_s
            for rate in rates[i * steps_per_min : (i + 1) * steps_per_min]
        )
        cumulative += grams
        row["interval_water_loss_g"] = grams
        row["cumulative_water_loss_g"] = cumulative
    return rows


def summarize(rows, cfg):
    """Summarize both nodes relative to their own baselines."""
    base = rows[0]
    window = rows[: cfg.duration_min + 1]
    exposure, final, recovery = window[1:], window[-1], rows[-1]
    peak = max(exposure, key=lambda row: row["head_core_c"])
    recovery_peak = max(
        rows[cfg.duration_min + 1 :], key=lambda row: row["head_core_c"]
    )
    delta = [row["head_core_delta_c"] for row in window]
    pelvis_peak = max(exposure, key=lambda row: row["pelvis_core_c"])
    pelvis_recovery_peak = max(
        rows[cfg.duration_min + 1 :], key=lambda row: row["pelvis_core_c"]
    )
    pelvis_delta = [row["pelvis_core_delta_c"] for row in window]

    def trapezoids(values):
        return fsum((a + b) / 2 for a, b in pairwise(values))

    return {
        "scenario": base["scenario"],
        "age_years": base["age_years"],
        "par": base["par"],
        "exposure_duration_min": cfg.duration_min,
        "recovery_duration_min": cfg.recovery_min,
        "mean_mrt_c": mean(row["mrt_c"] for row in exposure),
        "mean_utci_c": mean(row["utci_c"] for row in exposure),
        "initial_head_core_c": base["head_core_c"],
        "peak_head_core_c": peak["head_core_c"],
        "peak_head_core_delta_c": peak["head_core_delta_c"],
        "peak_core_minute": peak["minute"],
        "final_head_core_c": final["head_core_c"],
        "final_head_core_delta_c": final["head_core_delta_c"],
        "signed_core_integral_c_min": trapezoids(delta),
        "positive_core_integral_c_min": trapezoids([max(0, d) for d in delta]),
        "initial_pelvis_core_c": base["pelvis_core_c"],
        "peak_pelvis_core_c": pelvis_peak["pelvis_core_c"],
        "peak_pelvis_core_delta_c": pelvis_peak["pelvis_core_delta_c"],
        "peak_pelvis_core_minute": pelvis_peak["minute"],
        "final_pelvis_core_c": final["pelvis_core_c"],
        "final_pelvis_core_delta_c": final["pelvis_core_delta_c"],
        "signed_pelvis_core_integral_c_min": trapezoids(pelvis_delta),
        "positive_pelvis_core_integral_c_min": trapezoids(
            [max(0, d) for d in pelvis_delta]
        ),
        "recovery_peak_pelvis_core_c": pelvis_recovery_peak["pelvis_core_c"],
        "recovery_peak_pelvis_core_minute": pelvis_recovery_peak["minute"]
        - cfg.duration_min,
        "recovery_end_pelvis_core_c": recovery["pelvis_core_c"],
        "recovery_end_pelvis_core_delta_c": recovery["pelvis_core_delta_c"],
        "recovery_change_pelvis_core_c": recovery["pelvis_core_c"]
        - final["pelvis_core_c"],
        "mean_skin_c": mean(row["mean_skin_c"] for row in exposure),
        "end_skin_c": final["mean_skin_c"],
        "peak_skin_c": max(row["mean_skin_c"] for row in exposure),
        "exposure_water_loss_g": final["cumulative_water_loss_g"],
        "recovery_water_loss_g": recovery["cumulative_water_loss_g"]
        - final["cumulative_water_loss_g"],
        "recovery_peak_head_core_c": recovery_peak["head_core_c"],
        "recovery_peak_minute": recovery_peak["minute"] - cfg.duration_min,
        "recovery_end_head_core_c": recovery["head_core_c"],
        "recovery_end_head_core_delta_c": recovery["head_core_delta_c"],
        "recovery_change_head_core_c": recovery["head_core_c"] - final["head_core_c"],
        "recovery_end_skin_c": recovery["mean_skin_c"],
    }


COMPARISON_METRICS = (
    "mean_utci_c",
    "peak_head_core_delta_c",
    "final_head_core_delta_c",
    "positive_core_integral_c_min",
    "mean_skin_c",
    "exposure_water_loss_g",
    "recovery_end_head_core_delta_c",
    "peak_pelvis_core_delta_c",
    "final_pelvis_core_delta_c",
    "positive_pelvis_core_integral_c_min",
    "recovery_end_pelvis_core_delta_c",
    "recovery_change_pelvis_core_c",
)


def pairs(summaries):
    """Yield matched sequence contrasts within profiles."""
    grouped = {
        (row["age_years"], row["par"], row["scenario"]): row for row in summaries
    }
    for age, par in PROFILES:
        for ref, other in combinations(tuple(schedules())[:4], 2):
            a, b = grouped[age, par, ref], grouped[age, par, other]
            yield dict(
                age_years=age,
                par=par,
                reference_scenario=ref,
                comparison_scenario=other,
                contrast="exact_order_reversal"
                if (ref, other) == ("sun_then_shade", "shade_then_sun")
                else "matched_exposure_sequence",
                **{f"difference_{key}": b[key] - a[key] for key in COMPARISON_METRICS},
            )


def sensitivities(base, summaries):
    """Evaluate one-factor variations of the reversed sequences."""
    variants = {
        "reference": base,
        "cooler_warmup_24c": replace(base, warmup_temp_c=24),
        "warmer_warmup_28c": replace(base, warmup_temp_c=28),
        "narrower_mrt_gap_55_45c": replace(base, sun_mrt_c=55, shade_mrt_c=45),
        "wider_mrt_gap_65_35c": replace(base, sun_mrt_c=65, shade_mrt_c=35),
        "shorter_exposure_30min": replace(base, duration_min=30),
        "longer_exposure_90min": replace(base, duration_min=90),
        "finer_step_5s": replace(base, step_s=5),
        "coarser_step_60s": replace(base, step_s=60),
    }
    lookup = {(r["scenario"], r["age_years"], r["par"]): r for r in summaries}
    for label, cfg in variants.items():
        for age, par in PROFILES:
            for name in ("sun_then_shade", "shade_then_sun"):
                row = (
                    lookup[name, age, par]
                    if label == "reference"
                    else summarize(run_case(name, age, par, cfg), cfg)
                )
                reference = lookup[name, age, par]
                yield dict(
                    variant=label,
                    step_s=cfg.step_s,
                    warmup_temp_c=cfg.warmup_temp_c,
                    sun_mrt_c=cfg.sun_mrt_c,
                    shade_mrt_c=cfg.shade_mrt_c,
                    **row,
                    **{
                        f"change_from_reference_{key}": row[key] - reference[key]
                        for key in COMPARISON_METRICS
                    },
                )


def write_csv(path, rows):
    """Export rows in their declared column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Run the simulation experiment and export CSV outputs."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--skip-sensitivity", action="store_true")
    args = parser.parse_args()
    cfg = Config()
    all_runs = [
        run_case(name, age, par, cfg) for name in schedules() for age, par in PROFILES
    ]
    summaries = [summarize(rows, cfg) for rows in all_runs]
    write_csv(args.data_dir / "exposure_scenarios.csv", input_rows())
    write_csv(args.data_dir / "human_profiles.csv", profile_rows())
    write_csv(
        args.output_dir / "simulation_results.csv",
        (row for run in all_runs for row in run),
    )
    write_csv(args.output_dir / "summary.csv", summaries)
    write_csv(args.output_dir / "paired_comparisons.csv", pairs(summaries))
    print(
        f"Completed {len(all_runs)} baseline runs; exported {sum(map(len, all_runs))} minute rows.",
        flush=True,
    )
    if not args.skip_sensitivity:
        outcomes = list(sensitivities(cfg, summaries))
        write_csv(args.output_dir / "sensitivity.csv", outcomes)
        print(
            f"Exported {len(outcomes)} sensitivity summaries (including 8 reference cases).",
            flush=True,
        )


if __name__ == "__main__":
    main()
