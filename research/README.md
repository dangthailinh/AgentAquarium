# AgentAquarium research report

[Project](../README.md) · [Session index](sessions.csv) · [Behavior logs](behavior.zip) · [Inheritance logs](inheritance.zip) · [Selection logs](selection.zip) · [Population logs](population.zip)

## Questions and design

The study asks how individual fish adapt to rewards, whether offspring can refine a transferred policy, and how these mechanisms relate to hunting, escape and population persistence. The tank is the unit of replication for population outcomes. Observations within a tank share resources, ancestry and exposure to predators.

The original inventory held 68 trial profiles. The [session index](sessions.csv) covers 42 primary sessions. Its `ml_comparison` column marks 25 sessions used in learning comparisons. The other 26 profiles outside the primary set include pilots and partial runs. Resumed tanks have cumulative counters.

| Stage | Primary sessions | Learning comparison sessions | Scope |
|---|---:|---:|---|
| Phases 1–2 | 6 | 6 | A3, A4, B3, B5, Alive, Blive |
| DQ3 | 4 | 4 | Afilm and Bfilm, two sessions per tank |
| DQ4 selection | 8 | 3 | Full, Cold, Control |
| DQ4–DQ5 population | 15 | 6 | Family/Plain, Agent5/Control5, ReefL/ReefC |
| DQ5 behavior | 6 | 6 | E/F, G/H, I/J |
| Checkpoint compatibility | 3 | 0 | Load3, Load4, Load5 |
| **Total** | **42** | **25** | |

Each living cohort starts with 11 adult pairs, including eight adult predators, and 20 juveniles from seven prey species. The keeper and habitat objects are tracked separately. Genetic seeds match within the paired comparisons. Swimming, spawning and capture events vary across runs.

## From schooling to online learning

An early eight-fish comparison tracked the positions of red tails every 0.5 seconds. Median on-screen pairwise separation was 556 pixels in the original recording and 160 pixels in the schooling condition. The tracker retained 92 and 85 frames, respectively. This measure describes clustering and depends on visibility.

In the 42-fish practice trials B3 and B5, all 42 fish updated their values. The two sessions produced 6,193 and 6,242 Q updates, respectively. Fixed-policy controls recorded zero updates. Both groups accumulated 13 captures across two practice runs. Captured fish were released in practice. The pooled frame rates were 51.4 FPS for fixed tactics and 54.0 FPS for learning, with appreciable run-to-run variation. [Performance table](performance.csv)

### State, action and reward

A fish first checks for danger, then accessible prey, then food. Each task has near and far states. The near-distance thresholds are 98, 155 and 128 game units for escape, pursuit and feeding, respectively. Each fish holds six rows of three action values.

| Task | Action 0 | Action 1 | Action 2 |
|---|---|---|---|
| Forage | Approach food | Return to a remembered site | Detour around risk |
| Hunt | Use the species approach | Take the upper flank | Take the lower flank |
| Escape | Swim directly away | Turn upward | Dive |

At a decision interval of roughly 0.39–0.49 game seconds, the previous action receives credit for progress, intake, stress and outcomes. A successful strike scores +6. Escape scores +3 before the stress adjustment. Capture or death sets a terminal target of −7. Confidence in food and danger memories decays by factors of 0.972 and 0.89 per decision.

```text
exploration = 0.055 + 0.26 / (1 + updates / 15) + 0.06 × personality
alpha       = 0.24 + 0.12 × plasticity
target      = reward + 0.82 × max_a Q(next_state, a)    on continuing transitions
Q(s,a)      = clip(Q(s,a) + alpha × (target − Q(s,a)), −38, 38)
```

The agent explores or chooses the highest-valued action. A separate counter tracks learned departures from action 0 during exploitation. The recorded number of Q updates measures activity. Performance measures include food encounters, catches, escapes and survival. [Policy and reward implementation](../FishLab/Native/learning.py)

## DQ3 · Experience transfer

When the mother has learned, the offspring receives 40% of each maternal Q value, remembered coordinates and 35% of memory confidence. Its own update count starts at zero. Motor weights start from scratch. The birth logger reads the observed fish's identity and records the mother and child on the same simulation step.

All 31 offspring in the learning tank matched the initialization rule. All 38 offspring in the fixed-policy tank had zero Q values. In Bfilm1, birth records 3 and 9 follow one family. The mother's value for returning to a distant feeding site was 0.306161. Her offspring started at 0.122465, reached 0.632401 after 32 personal updates and passed 0.252960 to the next generation. The value is an estimate of future reward. [DQ3 summary](inheritance-dq3.csv) · [Birth records](inheritance.zip)

## DQ4 · Inheritance and selection

Six diploid loci regulate growth, thermal optimum, oxygen demand, swimming thrust, vigilance and learning plasticity. Each parent contributes one allele per locus. In the default model each copied allele has a 4% chance of mutation. A random signed change of magnitude 0.04–0.22 reverses direction at the bounds. These are simulation parameters. Individual energy, maturity, mate availability and successful hatching determine reproductive contribution. [Genetics](../FishLab/Native/genetics.py) · [Lineage](../FishLab/Native/lineage.py)

| Condition | Seed | Fish alive at about day 240 | Transfers | Q updates |
|---|---:|---:|---:|---:|
| Full | 705 | 25 | 94 | 17,335 |
| Cold, learning from zero | 705 | 4 | 0 | 12,423 |
| Control, fixed actions | 705 | 8 | 0 | 0 |
| Neutral, trait effects disabled | 705 | 31 | 82 | 18,515 |
| Fixed, mutation disabled | 705 | 42 | 93 | 17,150 |
| Confirm, full model | 1729 | 35 | 100 | 17,781 |

The audit checked 479 births, 5,748 allele copies and 202 mutation events. The two full-model tanks recorded 194 successful transfers. For each trait, the selection differential is the mean deviation of founders from their own species average, weighted by hatched offspring. Vigilance differentials were +0.0572 in Full and +0.0676 in Confirm. Each condition and seed has only one tank. [Selection table](selection-dq4.csv)

The maternal generation label includes the 20 introduced F1 juveniles. Two-parent depth starts at zero for every founder and increases by one from the greater parental depth.

## DQ5 · Learning movement and predicting opponents

- **Motor adaptation.** Each task has five weights for lateral displacement, vertical displacement, shelter preference, turn persistence and prediction lead. Feedback is recorded for commands executed by Swim. The fish changes weights in proportion to a trial perturbation and the reward advantage over its recent baseline.
- **Social learning.** A compatible neighbor within 310 units can demonstrate an action on the same task. The action must have earned more than 0.28 in the last 1.6 game seconds. Its contribution starts at up to 18% and decreases with experience.
- **Coordination.** A short signal marks a target. Two predators tracking the same prey receive press and block roles according to ID. The designer supplies the roles. Fish adjust their trajectories while carrying them out.
- **Forecasting.** Online regularized regression estimates how much of the last Y/Z displacement will persist. Each prediction is scored before the next update. A target change starts a fresh track. [Implementation](../FishLab/Native/adaptation.py)

### Sampling and replay

The learner keeps every hunt and escape transition as well as first and terminal transitions. The food budget in a session is `8 + 0.48 × (hunt updates + escape updates) + 0.009 × food observations`. Each fish retains its latest eligible combat transition. An underrepresented task can receive up to six replays within 14 decisions. Each replay uses 45% of the direct learning rate. Update shares therefore differ from the shares of total learning weight.

| Tanks | Food updates | Hunt updates | Escape updates | Hunt / escape replays included |
|---|---:|---:|---:|---:|
| E + G | 2,254 | 2,164 | 1,823 | 105 / 963 |
| I | 1,073 | 1,218 | 757 | 19 / 428 |
| J, basic Q | 14,016 | 1,214 | 480 | 0 / 0 |
| ReefL | 4,780 | 4,766 | 4,493 | 40 / 2,728 |

### Behavioral outcomes

Within each cell, the first number is the expanded learner and the second is basic Q. All six runs used 8× ecological speed. E–H used an earlier shelter configuration. I and J used the revised juvenile exposure model.

| Pair | Genetic seed | Days | Food encounters | Captures | Escapes | Final population |
|---|---:|---:|---:|---:|---:|---:|
| E/F | 705 | 190 | 1,388 / 1,305 | 18 / 24 | 49 / 54 | 48 / 46 |
| G/H | 1729 | 190 | 1,287 / 1,147 | 19 / 26 | 67 / 56 | 46 / 44 |
| I/J | 705 | 150 | 980 / 1,040 | 9 / 5 | 41 / 29 | 51 / 48 |

The food counter requires proximity to a food patch with a ration over 0.55 and a 2.5-second interval per fish. An escape can result from the predator losing interest. One pursuit can contain multiple paired commands. Capture counts depend on opportunity, so a per-pursuit success rate would require a separate denominator. [E–H results](behavior-eh.csv) · [I–J results](behavior-ij.csv)

### Prediction error

The audit computes `RMSE = sqrt(sum(dY² + dZ²) / predictions)` on observations of the same opponent. The baseline predicts its last observed position. Relative reduction is `100 × (1 − RMSE / baseline)`.

| Tank | Days | Scored predictions | Learned RMSE | Baseline | Reduction |
|---|---:|---:|---:|---:|---:|
| E | 190.77 | 765 | 42.286 | 52.606 | 19.62% |
| G | 190.84 | 764 | 47.557 | 57.297 | 17.00% |
| I | 150.21 | 930 | 46.646 | 56.167 | 16.95% |
| Agent5 | 611.44 | 2,578 | 71.591 | 75.621 | 5.33% |
| ReefL | 612.72 | 2,797 | 88.748 | 88.792 | 0.05% |

The two long runs used genetic seed 751 and an extra 5× Unreal clock multiplier. Build, duration and population composition changed together. These observations cannot isolate the effect of duration on predictive accuracy. [Long-run data](long-run-learning.csv)

### Repeated movement patterns

The detector requires at least one unit of physical motion, at least two of the first four absolute weights at or above 0.18, and the same sign pattern on at least three samples spanning two days. Groups use tank, fish ID, task, baseline action and signature. Multiple fish may use the same combination.

| Observation | Adjustment | Positive reward samples |
|---|---|---:|
| E · Narrowleaf 2005 | Aim lower and maintain a turn while foraging | 62/119 |
| E · Milk Tooth 10000 | Aim lower and steer away from cover while hunting | 8/10 |
| G · Whiskers 2011 | Move laterally toward shelter during direct escape | 2/3 |
| I · Wide Lip 1002 | Reduce turning persistence and steer away from cover when hunting | 9/9 |

In I, 719 demonstrations were accepted and 821 paired commands executed. Four captures followed paired commands on the same target. The detector found 58 repeated combinations in 21 fish. Escape patterns in that tank fell below the screening threshold. A positive reward can reflect a smaller distance to prey before capture. [E–H patterns](patterns-eh.csv) · [I–J patterns](patterns-ij.csv)

## Habitat and long-run population

The model represents 16 habitat patches, including floating and submerged vegetation, algae and shelter. Light, season, oxygen, temperature, current, suspended sediment, nutrient supply and local competition affect movement or life history. Mutation occurs when alleles are copied. Habitat changes the reproductive outcomes of carriers.

ReefL reached maternal generation 14 and two-parent depth 20. It ended with 52 fish across 10 species after 255 births and 245 deaths. The fixed control ReefC ended with 51 fish across 11 species. Of the offspring born early enough to observe maturation, 201/243 and 209/235 reached the age threshold, respectively. ReefL recorded 14,039 Q updates, 8,466 motor updates, 3,212 social adoptions, 975 paired commands and six following captures. Family_dq5 continued a DQ4 aquarium to day 775.34. [Population records](population.csv) · [Resumed tanks](resumed-tanks.csv)

## Reproducing the analysis

From the project root, run these commands using Python 3.11. Each output path must be fresh. The [quick start](../README.md) covers tanks I and J.

```sh
python -m zipfile -e research/behavior.zip analysis-output/behavior
python -m zipfile -e research/selection.zip analysis-output/selection
python -m zipfile -e research/population.zip analysis-output/population
python -X utf8 FishLab/Native/audit_behavior.py analysis-output/behavior/E analysis-output/behavior/F analysis-output/behavior/G analysis-output/behavior/H --out analysis-output/eh
python -X utf8 FishLab/Native/audit_selection.py analysis-output/selection/Full analysis-output/selection/Cold analysis-output/selection/Control --out analysis-output/dq4
python -X utf8 FishLab/Native/audit_selection.py analysis-output/population/ReefL analysis-output/population/ReefC --out analysis-output/dq5
```

- `behavior.zip` contains E, F, G, H, I and J. Each directory contains a run configuration, checkpoints, numbered event files and trace frames. The audit reproduces 28,426 feedback rows for E–H and 11,174 for I–J.
- `selection.zip` contains Full, Cold, Control, Fixed, Neutral and Confirm. `population.zip` contains Family, Plain, Small, Agent5, Control5, ReefL and ReefC. `inheritance.zip` contains four DQ3 sessions.
- `Entries` records individual initialization. `Births` pairs maternal and offspring values. `Pedigree` records both parents and the inherited alleles. `Steps` records the first update. `Deaths` records losses. The audit accepts a rounding tolerance of 0.000002.
- For long-run forecasts select the complete `Reef-A.txt` or `Reef-B.txt` checkpoint with the highest revision, identified by the last value of the first line and a final `END` line. Remove the DQ5 label and index from zero. Entry 33 counts predictions and entries 38–39 contain the two sums of squared errors. An empty RMSE cell indicates that no forecast could be scored.
- For new behavior runs supply the launcher’s `Trial-…/Saved` folder to the audit. Use a new closed cohort with tracing enabled and no purchases or restarts.

## Limits and follow-up experiments

The current experiments combine changes to motor control, observation, coordination and replay. Independent repetitions and one-component-at-a-time comparisons would help estimate their separate effects. The simulator allows closely related fish to mate and omits inbreeding depression. To measure improvement across generations, compare age- and species-matched cohorts under the same prey exposure, build and clock. Report outcomes per tank, including capture per pursuit, survival to maturity, offspring survival and forecast error.

The learning rule follows the tabular framework of [Watkins and Dayan (1992)](https://www.gatsby.ucl.ac.uk/~dayan/papers/wd92.html). The initialization experiment draws on the transfer-learning framework reviewed by [Taylor and Stone (2009)](https://www.jmlr.org/papers/v10/taylor09a.html). The specific transfer fractions and simulated traits are design choices in AgentAquarium.
