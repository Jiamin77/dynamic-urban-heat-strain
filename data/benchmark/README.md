# Public transient JOS-3 benchmark

Run from the repository root:

```bash
uv run python src/benchmark_jos3.py
```

Or use the repository's Python environment and run `python src/benchmark_jos3.py`. The command uses the pinned `pythermalcomfort==4.8.1` package, fetches the checksum-pinned reference CSV from the upstream public repository, and writes `results/benchmark_predictions.csv` and `results/benchmark_metrics.csv`. To avoid a network request, download the pinned CSV oneself and pass `--reference-csv /path/to/file.csv`; the same SHA-256 check is enforced. The repository does not redistribute digitized human observations.

## Protocol and meaning

We reproduce the released [pythermalcomfort manuscript example](https://github.com/pythermalcomfort/pythermalcomfort/blob/a0e7ae2a9a0178f24b33fdd75f06f27e9f00ba76/examples/manuscript-v4/jos3_transient_validation.py), using the same subject anthropometry, regional clothing, posture, physical activity ratio (PAR), humidity and operative temperatures. For each condition, simulate three subjects through 100 min preconditioning (10-minute model steps), a 60 min baseline, a 120 min hot (42.5 °C, A-FIG.6) or cold (18 °C, B-FIG.2) challenge and 60 min recovery (1-minute model steps after preconditioning), without resetting their state. Average the three model trajectories, matching the averaged experimental curves. The predictions CSV uses recorded minutes 0–240; minute 0 is the end of preconditioning.

The `pelvis_core_c` output is JOS-3's simulated pelvis core node, a proxy for comparison with measured rectal temperature in the upstream example. The modeled mean skin temperature is compared with the measured mean skin temperature as supplied by upstream. The park analysis uses the head core node as its prespecified indicator; its values are not interchangeable with this benchmark's pelvis node or a measured rectal temperature. The benchmark does not validate the park experiment, the age effect or any intervention.

## Error calculation

The local metrics CSV reports RMSE, mean absolute error and signed mean error (modeled minus measured), all in °C. Match only the 49 directly comparable times per condition (every five minutes from minute 0 through 240); do not interpolate measured values or treat these average trajectories as 49 independent subjects. The metrics are our summary of the reproduced predictions, rather than error statistics reported by the upstream example.

## Sources

- [Pinned digitized reference CSV](https://raw.githubusercontent.com/pythermalcomfort/pythermalcomfort/a0e7ae2a9a0178f24b33fdd75f06f27e9f00ba76/examples/jos3_output_example/human_subject_experiment_dataset_Stolwijk1966.csv); SHA-256: `db8bc14895384518003f1f77fbd05dfc62c99f504bbb866a188539bffe37b7b0`. See [upstream reference provenance](https://github.com/pythermalcomfort/pythermalcomfort/blob/a0e7ae2a9a0178f24b33fdd75f06f27e9f00ba76/examples/jos3_output_example/README.md).
- Stolwijk and Hardy (1966), [Partitional calorimetric studies of responses of man to thermal transients](https://doi.org/10.1152/jappl.1966.21.3.967).
- Hardy and Stolwijk (1966), [Partitional calorimetric studies of man during exposures to thermal transients](https://doi.org/10.1152/jappl.1966.21.6.1799).
- Takahashi et al. (2021), [Thermoregulation model JOS-3 with new open source code](https://doi.org/10.1016/j.enbuild.2020.110575).

## Reproduction check

The unmodified upstream example was also executed against the same pinned data and model. Its four averaged trajectories matched the CSV values produced here within 3.4 × 10⁻¹¹ °C (output rounding). Running this repository's command with automatic download and with the identical local CSV gave byte-identical outputs in the verification environment. RMSE was 0.228 °C (hot, pelvis-versus-rectal), 0.568 °C (hot, mean skin), 0.196 °C (cold, pelvis-versus-rectal) and 0.906 °C (cold, mean skin).
