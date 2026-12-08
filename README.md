# Dynamic Urban Heat Strain

![Head-core and pelvis-core responses for the two reversed sequences across four reference profiles](figures/core_node_comparison.png)

## PhD Research Proposal

- [Research Proposal (PDF)](proposal/FT_JIAMIN_RP.pdf)
- [LaTeX Source](proposal/FT_JIAMIN_RP.tex)

The proposal incorporates the preliminary dual-node analysis of transient physiological responses under different sun–shade exposure sequences.

![Overview of the preliminary JOS-3 experiment and PhD research questions](figures/research_question.png)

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

The sensitivity table contains 72 summaries: eight reused reference cases and 64 additional simulations (two sequences × four profiles × eight single-factor variants). These vary preconditioning air and radiant temperature (24/28 °C), the sun/shade MRT pairs (55/45 or 65/35 °C), total exposure (30/90 minutes), or integration step (5/60 s, relative to the 10 s baseline).

## 3. Results and interpretation

All four balanced sequences had **50 °C mean radiant temperature** and **40.11 °C mean environmental UTCI**. The table isolates the direct reversal: **shade first (sun last) minus sun first**, across the four age/activity profiles.

| Outcome | Head-core difference | Pelvis-core difference | Same direction or tie across all 24 matched contrasts |
|---|---:|---:|---:|
| Peak elevation during exposure | +0.026 to +0.170 °C | +0.042 to +0.088 °C | 20/24 |
| End-of-exposure elevation | +0.133 to +0.175 °C | +0.047 to +0.088 °C | 24/24 |
| Positive exposure temperature–time integral | −4.13 to −1.56 °C·min | −4.26 to −2.13 °C·min | 24/24 |
| Elevation after 20 minutes of recovery | +0.016 to +0.049 °C | +0.038 to +0.065 °C | 24/24 |

The ranges are shade-first minus sun-first. With later sun, both nodes reached a higher exposure peak and ended exposure and recovery warmer in all four profiles. Earlier sun produced a larger positive exposure integral at both nodes. Across the four balanced histories, the peak ordering depended on the node in four of the 24 pairwise contrasts. The two nodes agreed on the direction or tie for all comparisons of endpoint elevation, positive integral and end-of-recovery elevation.

Across the 32 additional reversal pairs, the positive integral favoured later sun and end-of-recovery elevation favoured earlier sun at both nodes in every pair. Later sun produced higher peaks and exposure endpoints at the head node in all 32 pairs and at the pelvis node in 30. Both pelvis exceptions occurred for the 70-year profiles under 30-minute exposure. The four reference peak-order disagreements among the balanced histories all involved the 5-minute alternation.

Each node is centred on its own end-of-preconditioning temperature. The exposure peak is the maximum across minute-end exposure samples. Positive integrals use trapezoids on nonnegative minute-sampled elevations, starting with baseline. Head and pelvis are local JOS-3 nodes. The benchmark uses the pelvis node as a proxy when comparing with measured rectal temperature. The park scenarios are synthetic and provide modelled contrasts for the specified profiles. Independent physiological validation would require measured responses under relevant exposures.

## 4. Reproduce the study and inspect the files

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root (PowerShell, macOS or Linux). The lockfile pins the Python dependencies; the study targets Python 3.12.

```text
uv sync --locked
uv run --locked python src/benchmark_jos3.py
uv run --locked python -m src.run_simulation
uv run --locked python src/plot_results.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest
```

| Artifact | Use |
|---|---|
| [Minute-by-minute results](results/simulation_results.csv) | Minute 0 is the end of preconditioning; minutes 1–60 are exposure and 61–80 are recovery. |
| [Run summaries](results/summary.csv) | Compare peak and end-of-exposure head- and pelvis-core elevations, timing, mean skin temperature, evaporative/respiratory water loss and recovery. |
| [Paired contrasts](results/paired_comparisons.csv) | The exact reversal estimates the order effect with identical exposure duration. Other contrasts compare alternation patterns or controls. |
| [Sensitivity runs](results/sensitivity.csv) | Vary one setting at a time for the exact reversal; this is not uncertainty quantification. |
| [Exposure schedules](figures/exposure_sequences.png), [trajectories](figures/core_temperature.png), [profile contrasts](figures/age_activity_effects.png), [UTCI comparison](figures/utci_comparison.png) | Four figures generated directly from the checked-in results. |
| [Reading notes](LITERATURE.md) | Eight references and tools, with notes on what transfers to this study. |
