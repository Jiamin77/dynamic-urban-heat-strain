# Dynamic Urban Heat Strain

**A reproducible JOS-3 preliminary study of sun–shade sequence, age and activity.** Can two exposure histories with identical time in sun and shade produce different physiological trajectories? This experiment holds the distribution of radiant exposure constant and changes its timing. It uses synthetic conditions, not measurements or clinical endpoints.

**Main result.** The four balanced histories all averaged **40.11 °C UTCI**. Across the four reference profiles, putting the 30-minute sun block last (instead of first) increased the modelled head-core temperature peak by **0.026–0.170 °C** and its minute-60 increase by **0.133–0.175 °C**, yet **decreased** the positive temperature–time integral by **1.56–4.13 °C·min**. Metric choice changed which sequence ranked higher. After 20 minutes of identical recovery, late sun still had the higher head-core temperature in all four modelled pairs, by **0.016–0.049 °C**. These contrasts do not identify a safer real-world route.

![Head-core temperature trajectories in all four modelled profiles](figures/core_temperature.png)

## 1. Reproduce the public benchmark

The first stage reproduces the [pythermalcomfort v4.8.1 transient example](https://github.com/pythermalcomfort/pythermalcomfort/blob/v4.8.1/examples/manuscript-v4/jos3_transient_validation.py) for historical heat and cold exposures from Stolwijk and Hardy (1966). The example compares the modelled **pelvis core node** with measured rectal temperature, and also compares mean skin temperature. Using 49 aligned timestamps per case, local RMSE was 0.228/0.568 °C for pelvis-proxy core/mean skin in the warm case, and 0.196/0.906 °C in the cool case. These are local reproductions against upstream digitized data, not independent validation of older adults on park routes. The benchmark fetches the checksum-pinned public inputs on first run. See [benchmark notes](data/benchmark/README.md) and [metrics](results/benchmark_metrics.csv).

## 2. Define the factorial experiment

Each history lasts 60 minutes, followed by 20 minutes of identical seated recovery. Every simulation starts with standardized seated preconditioning. A single JOS-3 instance carries its thermal state through the exposure phases and into recovery.

| History | Schedule | Minutes in sun / shade |
|---|---|---:|
| Sun first | 30 min sun → 30 min shade | 30 / 30 |
| Shade first | Reverse the order above | 30 / 30 |
| 15-minute alternation | 15 min sun → 15 min shade, repeated twice | 30 / 30 |
| 5-minute alternation | 5 min sun → 5 min shade, repeated six times | 30 / 30 |
| All sun | Continuous sun | 60 / 0 |
| All shade | Continuous shade | 0 / 60 |

In the exposure phase, mean radiant temperature (MRT) is 60 °C in sun and 40 °C in shade. Air temperature is fixed at 35 °C, relative humidity at 50%, near-body air speed at 1.0 m/s and clothing at 0.5 clo. UTCI uses a separately specified assumed 10 m wind speed of 1.0 m/s. The 24 runs cross six histories with ages 25 and 70 and two activity settings: seated at PAR 1.2, and light activity at PAR 2.0 represented by a standing posture. That second contrast bundles posture with PAR. Age is a model input, not a sampled population group; other body dimensions and sex are held fixed. See the [input schedule](data/exposure_scenarios.csv), [profiles](data/human_profiles.csv), and [JOS-3 input/output and computation guide](docs/JOS3.md).

## 3. Run and inspect the results

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root (PowerShell, macOS or Linux). The lockfile pins the Python dependencies; the study targets Python 3.12.

```text
uv sync --locked
uv run --locked python src/benchmark_jos3.py
uv run --locked python -m src.run_simulation
uv run --locked python src/plot_results.py
uv run --locked python -m unittest discover -s tests -v
```

| Artifact | Use |
|---|---|
| [Minute-by-minute results](results/simulation_results.csv) | Minute 0 is the end of preconditioning; minutes 1–60 are exposure and 61–80 are recovery. |
| [Run summaries](results/summary.csv) | Compare peak and end-of-exposure head-core rise, timing, mean skin temperature, evaporative/respiratory water loss and recovery. |
| [Paired contrasts](results/paired_comparisons.csv) | The exact reversal estimates the order effect with identical exposure duration. Other contrasts compare alternation patterns or controls. |
| [Sensitivity runs](results/sensitivity.csv) | Vary one setting at a time for the exact reversal; this is not uncertainty quantification. |
| [Exposure schedules](figures/exposure_sequences.png), [trajectories](figures/core_temperature.png), [profile contrasts](figures/age_activity_effects.png), [UTCI comparison](figures/utci_comparison.png) | Four figures generated directly from the checked-in results. |
| [Reading notes](LITERATURE.md) | Eight references and tools, with notes on what transfers to this study. |
| [Research proposal (PDF)](proposal/main.pdf) · [LaTeX source](proposal/main.tex) | Short supervisor-facing proposal with the pilot findings, interpretation and next validation steps. |

**How to read the outputs.** Head-core temperature is the specified local model node, not a measured rectal temperature or a unique whole-body core estimate. Positive temperature–time integral reports the area above the modelled pre-exposure baseline, in °C·min. Water loss sums modelled evaporation and respiration, not all sweat produced. Report exposure and recovery separately; volume of results does not substitute for measurements.

## 4. Check sensitivity before extending the claims

The exact reversal was rerun for all four profiles under eight single-factor variants (64 additional runs). These vary preconditioning air and radiant temperature (24/28 °C), the sun/shade MRT pairs (55/45 or 65/35 °C), total exposure (30/90 minutes), or integration step (5/60 s, relative to the 10 s baseline). Late sun consistently gave a higher end-exposure head-core rise and lower positive temperature–time integral in this limited sweep. That directional comparison applies only to the exact reversal. It is not a global uncertainty analysis or a guarantee for the other patterns.

## 5. Move from the pilot to a park

Select one MOCORT site only after confirming the raw inputs are available at suitable positions and times: air temperature, MRT, humidity and near-body wind, plus route and activity timing. A UTCI raster alone cannot reconstruct those inputs. Use position–time matching, keep a provenance record, and validate relevant outputs against independent field data before making physiological or planning claims. The experiment does not show that age alone raises strain in the population, or that a particular shade schedule is safest.

The [earlier 30-minute proof of concept](https://github.com/Jiamin77/dynamic-urban-heat-strain/tree/b8c8e392e37168afb1e4e6a42f21c4f20d60e424) is retained as a historical Git revision. It used different exposures and should not be pooled with this factorial study.
