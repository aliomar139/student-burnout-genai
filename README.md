# Student burnout, study conditions and generative AI

Can a few survey questions flag students with a high burnout score? We asked 97 university students about workload, sleep and AI use, then tested two warning models. One question about workload did as well as eight.

**[Try both models in your browser](https://aliomar139.github.io/student-burnout-genai/)**

![The demo page. A slider changes how many high scorers the model finds and how many other students it flags by mistake, then an example is filled in and the two models disagree.](.github/demo.gif)

By Ali Omar and Abdallah Mestrah, supervised by Dr. Kassem Danach, Lebanese University.
[Paper](paper/md/manuscript.md) · [Validation report](results/25-random-forest-validation-report.md) · [Slides](https://aliomar139.github.io/student-burnout-genai/slides.html) · [Questionnaire](research/02-student-survey-questionnaire.md)

## What we found

High means a score of at least 4 on a 1 to 5 scale built from 12 Burnout Assessment Tool items. Seventeen of the 97 students reached it. The figures average five rounds of cross-validation on the same students.

| Warning model | High scorers found, of 17 | Flagged by mistake, of 80 | Recall | Precision |
| --- | ---: | ---: | ---: | ---: |
| Workload question alone (logistic regression) | 16.0 | 28.0 | 94.1% | 36.4% |
| Eight questions (random forest) | 14.8 | 28.0 | 87.1% | 34.7% |

- The difference between the two could be chance: the paired uncertainty intervals include zero.
- The forest beat all 199 runs on shuffled labels (p = .005), so it did learn something. Ranking measures split: the forest led on average precision (.527 against .423), the workload model on ROC AUC (.824 against .809).
- Adding three AI questions to five study questions cut the average error in predicting the burnout score from .618 to .588 points.

## Limits

- The survey ran once, with 97 students reached mainly through WhatsApp contacts and peers. Nobody has tested the models on new students.
- About two in three warnings were wrong. The models cannot diagnose burnout.
- The cutoff of 4 was chosen for this study and has no clinical validation.
- We compared many models on the same students, which can make results look better than they are. The [experiment history](research/06-data-analysis-and-experiment-history.md) lists the ones that failed too.
- Links between answers and burnout are associations. They do not show that AI use causes burnout.

## Run it

You need Python 3.12 and Node.js 22 or later. On Windows, in PowerShell:

```powershell
git clone https://github.com/aliomar139/student-burnout-genai.git
cd student-burnout-genai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r experiments/dependencies-xgboost.txt
.\.venv\Scripts\python.exe -m unittest discover -s experiments -p "test_*.py"
node --test "demo/*.test.mjs"
```

On macOS or Linux, use `.venv/bin/python` instead. Three tests skip because they need the private survey data.

To open the demo page on your own computer, run this and go to http://localhost:8000:

```powershell
python -m http.server 8000 --directory demo
```

## The two models

[`demo/model.json`](demo/model.json) holds both models as plain rules, and [`demo/score.js`](demo/score.js) reads them. The workload model warns when a student rates their workload 4 or 5 out of 5. The forest has 100 small decision trees.

The original forest file was lost, so this one is a refit from the recorded recipe on all 97 students. The accuracy figures come from cross-validating that recipe. The refit has no independent test, and its score is not a probability.

## Reproduce the results

The survey answers are private because students were promised that only summaries would be shared. With an authorized copy of the data, rebuild the demo models:

```powershell
.\.venv\Scripts\python.exe experiments/26-export-demo-models.py --data-root PATH_TO_PRIVATE_COPY
```

The script stops unless it reproduces the recorded recipe and matches scikit-learn on all 250,000 possible answer combinations.

To repeat the full validation, put `01-original-student-survey.csv` and `03-prepared-student-burnout-data.sav` in `data/` and run the three steps below. The first prints the run folder. The second took about 6.7 hours with four workers.

```powershell
.\.venv\Scripts\python.exe experiments/25-validate-random-forest-against-baselines-and-chance.py --stage real
$runFolder = Read-Host "Paste the run folder printed by the first command"
.\.venv\Scripts\python.exe experiments/25-validate-random-forest-against-baselines-and-chance.py --stage permutations --out $runFolder
.\.venv\Scripts\python.exe experiments/25-report-and-verify-random-forest-validation.py $runFolder
```

Package versions stay pinned to the ones used in the study so that results can be repeated. The [preparation notes](research/13-dataset-preparation-and-corrections.md) describe the columns and corrections.

## Folders

| Folder | Contents |
| --- | --- |
| `demo/` | The demo page and the exported models |
| `experiments/` | Numbered scripts, settings and tests |
| `results/` | Validation report, summary tables and figures |
| `paper/` and `presentation/` | Manuscript and slides |
| `research/` | Study design, data preparation and experiment history |
| `ExplainableAIBurnoutPapers/` | Reading list |

## Cite and reuse

Use the "Cite this repository" button on GitHub, or [CITATION.cff](CITATION.cff). Code is under the [MIT License](LICENSE). The paper, slides, notes, figures and summary results are under [CC BY 4.0](LICENSE-CC-BY-4.0.txt). The Burnout Assessment Tool questions belong to their authors and are not covered by either license.

Found a mistake? Open an issue, or read [CONTRIBUTING.md](CONTRIBUTING.md) first if you want to change something.
