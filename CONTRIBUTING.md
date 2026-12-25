# Contributing

Corrections, questions about the method and fixes to the demo page are welcome. Open an issue first for anything larger than a small fix.

## Where things are

- `demo/` is the web page: plain HTML, CSS and JavaScript with no build step.
- `experiments/` holds numbered scripts. Each reads the settings file with the same number, and later scripts import earlier ones, so a change to an early script such as 01, 10 or 11 can affect many others.
- `results/` holds published summaries. Scripts produce these files, so do not edit them by hand.
- `demo/model.json`, `model-check.json` and `tradeoff.json` must match the published results. The tests compare them.

## Before you open a pull request

Follow the setup in the [README](README.md#run-it), then run both test commands. For a change to the page, also check it on a phone-sized window, in dark mode and with the keyboard only.

## Participant privacy

Never commit survey answers, row numbers, submission times or a description of one person's answers, even without a name. Students agreed to summary reporting only. If you find something like that in the repository, report it privately as described in [SECURITY.md](SECURITY.md).
