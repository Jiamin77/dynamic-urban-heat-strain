"""Synthetic crossover of outdoor radiant exposure histories using JOS-3."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean

from pythermalcomfort.models import JOS3, utci


@dataclass(frozen=True)
class Stage:
    minutes: int
    setting: str
    activity: str
    tr: float
    par: float
    posture: str
    wind_body: float


REFERENCE = (
    Stage(10, "sun", "sitting", 58.0, 1.2, "sitting", 0.6),
    Stage(5, "mixed_shade", "slow_walk", 44.0, 2.0, "standing", 1.1),
    Stage(5, "shade", "slow_walk", 34.0, 2.0, "standing", 1.1),
    Stage(10, "shade", "sitting", 34.0, 1.2, "sitting", 0.6),
)
PATHS = {
    "sun_first": REFERENCE,
    "sun_last": (
        replace(REFERENCE[0], setting="shade", tr=34.0),
        *REFERENCE[1:3],
        replace(REFERENCE[3], setting="sun", tr=58.0),
    ),
}
TA, RH, WIND_10M, CLO = 33.0, 45.0, 1.5, 0.5


def run_path(route, stages, age, step_s):
    if not isinstance(step_s, int) or step_s <= 0 or 60 % step_s:
        raise ValueError("step_s must be a positive divisor of 60 seconds")
    model = JOS3(height=1.70, weight=70.0, fat=22.0, age=age, sex="male")
    head = model.body_names.index("head")
    model.tdb, model.tr, model.rh = 26.0, 26.0, 45.0
    model.v, model.clo, model.par, model.posture = 0.2, CLO, 1.2, "sitting"
    model.simulate(times=30 * 60 // step_s, dtime=step_s, output=False)

    def sample(minute, index=0, stage=None, env_utci=None):
        return {
            "path": route,
            "age_years": age,
            "minute": minute,
            "stage": index,
            "setting": stage.setting if stage else "warmup_end",
            "activity": stage.activity if stage else "sitting",
            "ta_c": TA if stage else 26.0,
            "tr_c": stage.tr if stage else 26.0,
            "rh_pct": RH,
            "wind_10m_m_s": WIND_10M if stage else None,
            "body_air_speed_m_s": stage.wind_body if stage else 0.2,
            "par": stage.par if stage else 1.2,
            "utci_c": env_utci,
            "head_core_c": float(model.t_core[head]),
            "mean_skin_c": float(model.t_skin_mean),
        }

    rows = [sample(0)]
    model.tdb, model.rh = TA, RH
    minute = 0
    for index, stage in enumerate(stages, start=1):
        model.tr, model.v, model.par, model.posture = stage.tr, stage.wind_body, stage.par, stage.posture
        env_utci = float(utci(tdb=TA, tr=stage.tr, rh=RH, v=WIND_10M, round_output=False).utci)
        for _ in range(stage.minutes):
            model.simulate(times=60 // step_s, dtime=step_s, output=False)
            minute += 1
            rows.append(sample(minute, index, stage, env_utci))
    return rows


def summarize(rows):
    core = [r["head_core_c"] for r in rows]
    skin = [r["mean_skin_c"] for r in rows]
    return {
        "path": rows[0]["path"],
        "age_years": rows[0]["age_years"],
        "mean_utci_c": mean(r["utci_c"] for r in rows[1:]),
        "head_core_start_c": core[0],
        "head_core_end_c": core[-1],
        "head_core_max_c": max(core),
        "head_core_max_minute": core.index(max(core)),
        "mean_skin_start_c": skin[0],
        "mean_skin_end_c": skin[-1],
        "mean_skin_max_c": max(skin),
        "mean_skin_max_minute": skin.index(max(skin)),
    }


def write_csv(destination, rows):
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--step-s", type=int, default=10, help="model timestep (divisor of 60); output interval is 1 minute")
    args = parser.parse_args()
    if args.step_s <= 0 or 60 % args.step_s:
        parser.error("--step-s must be a positive divisor of 60")
    runs = [run_path(route, stages, age, args.step_s) for age in (25, 70) for route, stages in PATHS.items()]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "timeseries.csv", [row for run in runs for row in run])
    results = [summarize(run) for run in runs]
    write_csv(args.output_dir / "summary.csv", results)
    for result in results:
        print(f"{result['age_years']:2} | {result['path']:9} | mean UTCI {result['mean_utci_c']:.2f} °C | "
              f"head core peak {result['head_core_max_c']:.3f} °C at {result['head_core_max_minute']} min")
    print(f"Saved {len(runs)} runs to {args.output_dir} (model step: {args.step_s} s).")


if __name__ == "__main__":
    main()
