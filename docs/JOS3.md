# Using JOS-3 to model a sun–shade sequence

**Question.** Can the order of sun and shade change predicted physiological heat strain when the total time in each environment stays the same? This is an idealised numerical experiment, not a human-subjects study or a forecast for a real park.

## 1. What the model calculates

JOS-3 represents the body as **17 segments**, including the head, trunk and limbs. The segments contain connected thermal nodes for tissue and blood. Core and skin temperatures can therefore differ across segments. The original JOS-3 paper describes **83 nodes**. The pinned `pythermalcomfort==4.8.1` implementation allocates **85 nodes** in its matrix while retaining the 17 segments. Document both numbers rather than treating the paper and software as identical. [Original model paper](https://doi.org/10.1016/j.enbuild.2020.110575) · [Pinned node indexing](https://github.com/pythermalcomfort/pythermalcomfort/blob/v4.8.1/pythermalcomfort/jos3_functions/matrix.py)

For each node, the change in stored heat reflects the balance of heat production, heat transfer between nodes through tissue and blood flow, and exchange with the environment. The body's surface exchanges heat by convection, radiation and evaporation; breathing also contributes heat loss. The model estimates thermoregulatory responses, such as sweating and changes in skin blood flow, using the current body state. It then updates the coupled node temperatures with an implicit, backward-difference matrix calculation. The previous temperatures enter the next step. That is why a change in radiation at the edge of a shade patch does not reset body temperature. [Version 4.8.1 solver](https://github.com/pythermalcomfort/pythermalcomfort/blob/v4.8.1/pythermalcomfort/models/jos3.py)

## 2. What goes in

| Input | Unit and role | Main experiment |
|---|---|---|
| `tdb` | Air temperature (°C); part of convective and evaporative exchange | 35 °C |
| `tr` | Mean radiant temperature (MRT, °C); summarises radiation at the person | 60 °C in sun; 40 °C in shade |
| `rh` | Relative humidity (%), not a 0–1 fraction | 50% |
| `v` | Local air speed around the body (m/s); affects convection and evaporation | 1.0 m/s, uniform across segments |
| `clo` | Clothing insulation (clo); may vary by body segment | 0.5 clo, applied uniformly for this idealised experiment |
| `par`, `posture` | Physical activity ratio and body posture | PAR 1.2 with sitting posture and 2.0 with standing posture as a proxy for light activity |
| Age, height, mass, sex and body fat | Inputs used to configure the reference person | Age 25 or 70; other characteristics matched across the four reference profiles |

The sun and shade inputs are **assumed**, not measurements. Only MRT differs between them. If an outdoor MRT dataset already includes the effect of shortwave solar radiation as well as longwave radiation, use that combined MRT and do not add the same shortwave gain as a separate heat source. Record how the MRT was produced, including any radiation components it omits. A single uniform MRT also does not resolve differences between body parts exposed to sun and shade.

**PAR is not met.** PAR is metabolic rate divided by that person's basal metabolic rate (BMR). In this implementation the approximate conversion is `met = PAR × BMR [W/m²] / 58.15 [W/m² per met]`. Equal PAR may imply unequal absolute metabolic heat production across ages because the model can assign different BMRs. PAR 2.0 is an illustrative activity input, not a measured walking speed. The two profiles also use different postures; their contrast is an activity–posture comparison, not an isolation of PAR alone. Match and report absolute metabolic heat in a separate sensitivity run if the question is the effect of age at matched heat generation. [JOS-3 API and input definitions](https://pythermalcomfort.readthedocs.io/en/latest/documentation/models.html)

**JOS-3 and UTCI use different wind inputs.** JOS-3 takes local air speed at the person, potentially by segment. Standard UTCI uses wind referenced to 10 m and assumes its own reference activity and clothing response; it does not use these four profiles. Give the UTCI wind its own stated reference value or a documented conversion rather than silently treating local wind as 10 m wind. In canopy and built-up settings, generic wind-height scaling can be unreliable. Compare time-weighted mean **minute-by-minute UTCI**; UTCI calculated from mean inputs is not generally the same quantity. [UTCI implementation and applicability limits](https://pythermalcomfort.readthedocs.io/en/latest/documentation/models.html#universal-thermal-climate-index-utci)

## 3. Run a continuous exposure

1. **Initialise a fresh model for each schedule–profile pair.** JOS-3 creates its thermoregulatory reference temperatures during construction under a model-defined neutral boundary condition. This internal calculation is not the experimental baseline.
2. **Apply the same preconditioning protocol to every pair.** The reference experiment uses 30 min of sitting at PAR 1.2, air temperature and MRT of 26 °C, 50% RH and local air speed of 0.2 m/s, with the same 0.5 clo as during exposure. Set minute 0 at the end of preconditioning, before the first exposure step. Keep the resulting temperature state. A common protocol does not require age profiles to reach identical temperatures.
3. **Update the environment once a minute.** Assign the inputs for a full 60-second interval, advance the same model instance, then record the state at the interval's end. The reference solver uses six 10-second substeps inside each minute; changing the numerical step does not change the input schedule. Never construct a new model or reset temperature when the input changes from sun to shade. Minute 1 corresponds to the end of the first interval; minute 31 corresponds to the end of the first minute under the new condition for a schedule that switches at minute 30.
4. **Append a common recovery condition.** After minute 60, apply the same 20-minute recovery condition to all schedules without resetting the body: 26 °C air and MRT, 50% RH, 0.2 m/s local air speed, seated at PAR 1.2 and unchanged clothing. Record recovery as a separate phase so that an exposure peak is not confused with a later peak during recovery.

**Worked comparison.** Give the same reference person 30 min at MRT 60 °C followed by 30 min at MRT 40 °C, then repeat with the order reversed. Keep air temperature, humidity, wind, clothing and activity fixed. Both runs have 50% shade and mean MRT of 50 °C during exposure, with the same distribution of the instantaneous UTCI inputs. Run both through the same 20 min recovery. The separately recorded trajectories show whether the model distinguishes the two schedules despite the identical aggregate exposure. The complete design adds 15-min and 5-min alternation and all-sun and all-shade controls. Six schedules × four age–activity profiles give 24 runs. The four mixed schedules isolate timing; the two controls change total radiation exposure.

## 4. Read the outputs

| Output | Interpretation |
|---|---|
| `t_core.head` (°C) | **Modelled head core-node temperature**, recorded alongside pelvis-core in every simulation. It is not whole-body core temperature, a measured rectal temperature or a clinical risk indicator. Do not label a head-core series as rectal. |
| `t_core.pelvis` (°C) | Modelled pelvis core-node temperature, recorded from the same model state as head-core and centred on its own minute-0 temperature. |
| `t_skin_mean` (°C) | Whole-body skin temperature averaged across segment skin nodes with body-surface-area weights; distinct from head skin and from any core node. |
| `weight_loss_by_evap_and_res` (g/s) | Modelled water-loss **rate** through skin (sweating and diffusion terms) and breathing. Multiply each solver substep's rate by its duration in seconds and sum to get grams; then aggregate into minute intervals. For instance, 0.015 g/s over 60 s contributes 0.9 g. The baseline row has no exposure duration and is excluded. This is neither measured dehydration nor a complete fluid balance; it does not account for intake or other routes of fluid loss. |

Use each run's minute-0 value to calculate baseline-relative temperature, `ΔT(t) = T(t) − T(0)`. The exposure peak uses minute-end exposure samples and excludes baseline and recovery. Report the exposure peak and its timing, the change at minute 60, and a recovery metric or full recovery curve, since core temperature can continue changing after the transition. For an integral of **positive** elevation, integrate `max(ΔT, 0)` over minutes (e.g., trapezoids across recorded temperature points) and label the units °C·min. A signed integral is a different measure: values below baseline subtract from the total. Keep exposure and recovery windows separate for the temperature and water-loss integrals, and report the integration convention. A small difference is a modelled contrast: evaluate its sensitivity to MRT contrast, preconditioning, fit-for-purpose node choice and numerical step size before making a substantive claim.

## 5. What the upstream benchmark does and does not establish

The [pinned upstream transient example](https://github.com/pythermalcomfort/pythermalcomfort/blob/v4.8.1/examples/manuscript-v4/jos3_transient_validation.py) replays hot and cold chamber transitions from the digitised Stolwijk and Hardy data. Each chamber case uses three reference participants aged 22–26, with 100 min of preconditioning, 60 min of baseline, a 120 min challenge, and 60 min of recovery. The example aggregates simulated trajectories and compares **modelled pelvis-core temperature** as a proxy for **measured rectal temperature**, alongside mean skin temperature. The benchmark uses pelvis-core as its rectal-temperature proxy. The synthetic scenario analysis reports both core nodes.

Reproducing those curves checks the software workflow against its reference case. It does **not** validate the age contrast, the choice of head-core output, or one-minute sun–shade changes outdoors. Takahashi et al. evaluated the original model in stable and transient conditions; the improvements they highlight for the age comparison are from cold exposures. [Forbes et al.'s older-adult benchmark](https://doi.org/10.1016/j.jtherbio.2025.104078) provides separate evidence from largely static indoor conditions. Use the park results to formulate testable hypotheses and evaluate sensitivity, not to establish that an exposure sequence causes a particular health outcome.
