# AgentAquarium

**Can a fish learn to intercept moving prey, remember a feeding site, and give its offspring a useful starting policy?** AgentAquarium is a multi-agent learning experiment built inside Drawquarium. The DQ5 model follows individual fish from their first decision through reproduction, recording which actions they take, which movements reach the game, and how rewards change their next decision.

[Research report](research/README.md) · [Session index](research/sessions.csv) · [Reproduce the measurements](#reproduce-the-measurements) · [Run the simulation](#run-the-simulation)

A new tank starts with 42 fish across 11 fictional species. Fish learn online while competitors, predators, shelter and food supplies change. Each fish keeps its own action values, spatial memories and motor weights.

![Distribution of learning updates and reduction in prediction error in five tanks](research/learning-outcomes.png)

## What the experiments show

- **Learning opportunities were uneven.** Foraging accounted for 92.5% of 38,800 observations in tanks E and G. Filtering repeated food samples and replaying rare encounters brought the update shares to 36.1% for foraging, 34.7% for hunting and 29.2% for escape. [Behavior data](research/behavior-eh.csv)
- **Movement changed after feedback.** In E and G, 2,115 updates could be checked against the direction the fish had tried. The weights moved in that direction 950 times and against it 1,165 times. The recorded patterns include lowering the aim point while hunting and steering toward cover while escaping. [Pattern data](research/patterns-eh.csv)
- **Prediction gains varied by setting.** Using recent displacement reduced position error by about 17–20% in three standard-clock tanks. The improvement in ReefL was 0.05%. The longer runs also used different seeds, builds and an accelerated engine clock. [Long-run measurements](research/long-run-learning.csv)
- **Hunting outcomes were mixed.** The expanded learner caught 18, 19 and 9 prey in the three paired comparisons. The basic Q learner caught 24, 26 and 5. More independent tanks are needed to estimate the effect on survival and capture rates. [Experimental design and limitations](research/README.md)

## Reproduce the measurements

The analysis uses Python 3.11 and its standard library. Start in a directory where you want to create the clone. The audit creates a fresh output directory. Choose a new output name for subsequent runs.

```sh
git clone https://github.com/dangthailinh/AgentAquarium.git
cd AgentAquarium
python -m zipfile -e research/behavior.zip analysis-output/behavior
python -X utf8 FishLab/Native/audit_behavior.py analysis-output/behavior/I analysis-output/behavior/J --out analysis-output/ij
```

Compare `analysis-output/ij/summary.csv` with [the reference table](research/behavior-ij.csv). The same command generates `timeline.csv`, `feedback.csv` and `patterns.csv`. The game and engine tools are only needed for new live trials.

## How a decision reaches the game

| Step | Implementation |
|---|---|
| Observe the nearest threat, prey or food and choose a tactic | [Q-learning and experience replay](FishLab/Native/learning.py) |
| Adjust the swimming target, observe a peer or track an opponent | [Motor learning, social learning and forecasting](FishLab/Native/adaptation.py) |
| Apply movement, resolve captures and update the tank | [Fish behavior](FishLab/Native/ecofish.py) · [Hunting](FishLab/Native/hunt.py) · [Habitat](FishLab/Native/habitat.py) |
| Pass on alleles and initialize the offspring's policy | [Genetics](FishLab/Native/genetics.py) · [Lineage](FishLab/Native/lineage.py) |
| Resume an aquarium or verify a recorded trial | [Checkpoints](FishLab/Native/tank_save.py) · [Behavior audit](FishLab/Native/audit_behavior.py) · [Selection audit](FishLab/Native/audit_selection.py) |

## Run the simulation

The native integration targets **Drawquarium Demo 1.00.5, build 27341318, Unreal Engine 5.6.1, Windows x64**. Python generates a version-specific patch. The fish execute their decisions in the game's `BP_Fish` Blueprint.

1. Use a separate working copy of the supported game. Place the repository files alongside `Drawquarium.exe`. The game supplies the `Drawquarium` and `Engine` directories.
2. The launcher builds its founder template from a compatible local one-fish tank. The recorded layout requires one pair of 4,671-byte tank saves, a ten-character texture identifier and the matching texture files. The template checks are in [school_fixture.py](FishLab/school_fixture.py).
3. Point `DQ_TOOLS` to a directory containing `retoc.exe` 0.1.5 and `repak.exe` 0.2.3. Run the following in PowerShell from the game copy. Use a fresh copy with no other `Drawquarium-Windows_0_P` patch installed.

```powershell
$env:DQ_TOOLS = 'C:\Tools\Unreal'
python -X utf8 FishLab/Native/build.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Copy-Item -Path .\FishLab\Native\AgentAquarium\Drawquarium-Windows_0_P.* -Destination .\Drawquarium\Content\Paks\
.\AgentAquarium.cmd --tank sample705 --seed 705 --fast --trace
```

Open the copied tank from the game menu. Close the game normally to commit a checkpoint. The launcher prints the path to the trial. F2 shows lineage, F3 cycles through learning metrics, F4 identifies individuals and F5 toggles the simulation rate.

| Option | Condition |
|---|---|
| Default | Expanded DQ5 learner |
| `--basic` | Original Q learner in the same planted environment |
| `--control` | Fixed tactics |
| `--no-transfer` | Offspring begin with zero action values and empty spatial memories |
| `--neutral` | Record genotypes with trait effects disabled |
| `--no-mutation` | Inherit alleles without mutation |
| `--trace` | Record motion and prediction samples for the audit |
| `--fast` | Start at 8× ecological speed |
| `--practice` | Maintain a 42-fish cohort for load measurements |
| `--classic` | Start the older 11-pair aquarium |

Use a fresh `--tank` name for each independent run. The name and condition select a checkpoint under `%LOCALAPPDATA%\AgentAquarium`. The seed controls genetic draws. Other game events remain stochastic.

## Data provenance

The experiment records were collected on 17 December 2026. This English edition includes the research code, original fish drawings, summary tables and selected numerical traces. The DQ3–DQ5 formats preserve the historical fish identifiers so the audits can replay the recorded data. The English labels and package name were introduced after data collection. Original game files, personal saves and machine-specific records are excluded from this public distribution.
