# Dynamic Urban Heat Strain

## 1. Research objective

Test whether changing the order of sun and shade changes modelled physiological heat strain, even when total time in sun and shade and mean environmental UTCI are identical. Compare the results across two age settings (25 and 70 years) and two activity–posture settings. All environmental inputs are synthetic.

## 2. Experimental procedure

### Reproduce the public benchmark

The first stage reproduces the [pythermalcomfort v4.8.1 transient example](https://github.com/pythermalcomfort/pythermalcomfort/blob/v4.8.1/examples/manuscript-v4/jos3_transient_validation.py) for historical heat and cold exposures from Stolwijk and Hardy (1966). The example compares the modelled **pelvis core node** with measured rectal temperature, and also compares mean skin temperature. Using 49 aligned timestamps per case, local RMSE was 0.228/0.568 °C for pelvis-proxy core/mean skin in the warm case, and 0.196/0.906 °C in the cool case. These are local reproductions against upstream digitized data, not independent validation of older adults on park routes. The benchmark fetches the checksum-pinned public inputs on first run. See [benchmark notes](data/benchmark/README.md) and [metrics](results/benchmark_metrics.csv).

### Run the 24 controlled simulations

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

The common protocol is 30 minutes of seated preconditioning, 60 minutes of exposure and 20 minutes of recovery. The model receives updated environmental inputs every minute and is solved in 10-second steps. Outputs are compared from the end-of-preconditioning baseline.

### Check sensitivity

The exact reversal was rerun for all four profiles under eight single-factor variants (64 additional runs). These vary preconditioning air and radiant temperature (24/28 °C), the sun/shade MRT pairs (55/45 or 65/35 °C), total exposure (30/90 minutes), or integration step (5/60 s, relative to the 10 s baseline).

## 3. Results and interpretation

All four balanced sequences had **50 °C mean radiant temperature** and **40.11 °C mean environmental UTCI**. The table isolates the direct reversal: **shade first (sun last) minus sun first**, across the four age/activity profiles.

| Outcome | Difference when sun comes last |
|---|---:|
| Peak head-core node temperature rise during exposure | +0.026 to +0.170 °C |
| Head-core node temperature rise at minute 60 | +0.133 to +0.175 °C |
| Positive head-core temperature–time integral during exposure | −4.13 to −1.56 °C·min |
| Head-core node temperature rise after 20 minutes of recovery | +0.016 to +0.049 °C |

![Head-core temperature trajectories in all four modelled profiles](figures/core_temperature.png)

**The metric changes the ranking.** Later sun produced a higher peak, but earlier sun produced a larger area above baseline across the hour. Across all eight sensitivity variants, the direct reversal retained the same directions for the **end-of-exposure temperature rise** and the **positive temperature–time integral**. This check applies to the two reversed sequences, not the two alternation patterns.

The head-core temperature is a local output node, not measured rectal temperature or a whole-body core estimate. Modelled water loss includes skin evaporation and respiratory loss, not all sweat. These results do not establish which route is safer or quantify a population age effect.

## 4. Reproduce the study and inspect the files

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

## 5. Limits and field inputs

Select one MOCORT site only after confirming the raw inputs are available at suitable positions and times: air temperature, MRT, humidity and near-body wind, plus route and activity timing. A UTCI raster alone cannot reconstruct those inputs. Use position–time matching, keep a provenance record, and validate relevant outputs against independent field data before making physiological or planning claims. The experiment does not show that age alone raises strain in the population, or that a particular shade schedule is safest.

The [earlier 30-minute proof of concept](https://github.com/Jiamin77/dynamic-urban-heat-strain/tree/b8c8e392e37168afb1e4e6a42f21c4f20d60e424) is retained as a historical Git revision. It used different exposures and should not be pooled with this factorial study.
