"""Refit the recorded forest and the workload-only baseline; export browser rules.

Needs the private participant files, which stay outside Git:
    python experiments/26-export-demo-models.py --data-root PATH_TO_PRIVATE_COPY

The selection step runs again and must reproduce the recorded recipe. The output
holds split rules on survey answers and rounded leaf scores. It holds no answers,
counts, averages, row numbers or times. Accuracy figures in the output come from
experiment 25; this all-data refit has no independent test of its own.
"""
import argparse
import importlib.util
from itertools import product
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('augmentation', Path(__file__).with_name('11-augment-high-burnout-classifiers.py'))
aug = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aug)
binary, training = aug.binary, aug.training

SEED = 271828
GENERATOR_OFFSET = 900000
RECIPE = {'ratio': 0, 'factor': 2, 'parameters': {'max_depth': 3, 'min_samples_leaf': 10}, 'threshold': .35}
SCORE_DECIMALS = 5


def read_json(name):
    return json.loads((ROOT/'experiments'/name).read_text(encoding='utf-8'))


def select_forest(X, y, folds, base, search, source):
    """Repeat the all-data selection of experiment 23."""
    pools = []
    for number, (tr, va) in enumerate(folds, 1):
        generated, _, _ = aug.pool(X.iloc[tr], y[tr], base, source['generator'],
                                   source['generator']['seed']+GENERATOR_OFFSET+number)
        pools.append((tr, va, generated))
    choices = []
    for ratio in [0, *source['ratios']]:
        parts = []
        for tr, va, generated in pools:
            Xt, Xv, labels, _ = aug.prepare(X.iloc[tr], y[tr], X.iloc[va], generated, ratio, base)
            parts.append((va, Xt, Xv, labels))
        best, _ = aug.search(search, 'forest', parts, y, SEED)
        choices.append((ratio, best))
    ratio, best = max(choices, key=lambda item: (*aug.choice_key(item[1]), -item[0]))
    return {'ratio': ratio, 'factor': best['factor'], 'parameters': best['parameters'],
            'threshold': best['chosen_threshold']['threshold']}


def fit_workload(X, y, folds, base, config, thresholds):
    """Apply experiment 25's workload-only rule to all students."""
    choices = []
    for factor in config['relative_high_weights']:
        held_out = np.full(len(y), np.nan)
        for tr, va in folds:
            Xt, Xv = aug.kernels.transform(base, ['workload'], X[['workload']].iloc[tr], X[['workload']].iloc[va])
            model = LogisticRegression(C=config['C'], max_iter=10000).fit(
                Xt, y[tr], sample_weight=aug.priority.weights(y[tr], factor, 1))
            held_out[va] = binary.probabilities(model, Xv)
        best, _ = binary.best_threshold(y, held_out, thresholds)
        choices.append({'factor': factor, 'chosen_threshold': best})
    best = max(choices, key=aug.choice_key)
    levels = pd.DataFrame({'workload': [1., 2., 3., 4., 5.]})
    Xt, Xv = aug.kernels.transform(base, ['workload'], X[['workload']], levels)
    model = LogisticRegression(C=config['C'], max_iter=10000).fit(
        Xt, y, sample_weight=aug.priority.weights(y, best['factor'], 1))
    return binary.probabilities(model, Xv) >= best['chosen_threshold']['threshold']


def column_sources(preprocessing, cols, allowed):
    """Find which survey answer drives each encoded column, and its encoded values."""
    middle = {col: allowed[col][0] for col in cols}
    reference = np.asarray(preprocessing.transform(pd.DataFrame([middle])[cols]), dtype=np.float32)[0]
    sources = [None]*len(reference)
    for col in cols:
        frame = pd.DataFrame([{**middle, col: value} for value in allowed[col]])[cols]
        encoded = np.asarray(preprocessing.transform(frame), dtype=np.float32)
        for j in np.flatnonzero((encoded != reference).any(axis=0)):
            assert sources[j] is None, 'An encoded column depends on two answers.'
            sources[j] = (col, dict(zip(allowed[col], encoded[:, j])))
    assert all(sources), 'An encoded column depends on no answer.'
    return sources


def export_tree(tree, sources, cols):
    """Nested rules: a number is a leaf; [question, answers going left, left, right] is a split."""
    def node(i):
        if tree.children_left[i] == -1:
            weights = tree.value[i][0]
            return round(float(weights[1]/weights.sum()), SCORE_DECIMALS)
        col, encoded = sources[tree.feature[i]]
        left = [value for value, x in encoded.items() if x <= tree.threshold[i]]
        return [cols.index(col), left, node(tree.children_left[i]), node(tree.children_right[i])]
    return node(0)


def score(trees, answers):
    """Vectorized reading of the exported rules, for checking against scikit-learn."""
    total = np.zeros(len(answers))
    for tree in trees:
        def walk(rule, mask):
            if not isinstance(rule, list):
                total[mask] += rule
                return
            question, left, yes, no = rule
            goes_left = np.isin(answers[:, question], left)
            walk(yes, mask & goes_left)
            walk(no, mask & ~goes_left)
        walk(tree, np.ones(len(answers), dtype=bool))
    return total/len(trees)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data-root', type=Path, default=ROOT, help='folder that contains the private data/ folder')
    parser.add_argument('--out', type=Path, default=ROOT/'demo/model.json')
    args = parser.parse_args()

    base = read_json('01-compare-score-prediction-baselines-settings.json')
    search = read_json('10-compare-high-burnout-classifiers-settings.json')
    source = read_json('11-augment-high-burnout-classifiers-settings.json')
    workload_config = read_json('25-validate-random-forest-against-baselines-and-chance-settings.json')['workload_baseline']
    training.ROOT = args.data_root.resolve()
    data = training.load_data(base)
    cols = base['input_sets']['small_b']
    X, y = data[cols], (data.burnout_score.to_numpy() >= 4).astype(int)
    assert np.bincount(y).tolist() == [80, 17]
    folds = list(StratifiedKFold(4, shuffle=True, random_state=SEED).split(X, y))

    with threadpool_limits(limits=1):
        selected = select_forest(X, y, folds, base, search, source)
        if selected != RECIPE:
            raise ValueError(f'Selection did not reproduce the recorded recipe: {selected}')
        wrapped, _ = training.make_model(base, cols, 'ridge')
        preprocessing = wrapped.estimator[:-1].fit(X)
        forest = binary.classifier('forest', RECIPE['parameters'], SEED).fit(
            preprocessing.transform(X), y, sample_weight=aug.priority.weights(y, RECIPE['factor'], 1))
        warns = fit_workload(X, y, folds, base, workload_config, search['probability_thresholds'])

        allowed = {col: base['category_levels'].get(col, [1, 2, 3, 4, 5]) for col in cols}
        trees = [export_tree(e.tree_, column_sources(preprocessing, cols, allowed), cols) for e in forest.estimators_]
        every = np.array(list(product(*allowed.values())))
        expected = binary.probabilities(forest, preprocessing.transform(pd.DataFrame(every, columns=cols)))
    got = score(trees, every)
    assert np.abs(got-expected).max() < 1e-5
    assert np.array_equal(got >= RECIPE['threshold'], expected >= RECIPE['threshold'])

    summary = pd.read_csv(ROOT/'results/25-model-comparison-summary.csv').set_index('method')
    evidence = {name: {key: round(float(summary.loc[name, key]), 4) for key in ['tp', 'fp', 'recall', 'precision']}
                for name in ['selected_rf', 'workload_logistic']}
    result = {
        'note': 'Refit from the recorded recipe on all 97 students. The original file was lost. '
                'Accuracy comes from cross-validating the procedure, not from testing this refit. Not a diagnosis.',
        'questions': [{'name': col, 'answers': allowed[col]} for col in cols],
        'forest': {'threshold': RECIPE['threshold'], 'trees': trees},
        'workload': {'warns_at': [level for level, warn in zip([1, 2, 3, 4, 5], warns) if warn]},
        'cross_validation': {'high_students': 17, 'below_high_students': 80, **evidence},
    }
    args.out.write_text(json.dumps(result, separators=(',', ':'))+'\n', encoding='utf-8', newline='\n')
    # Scikit-learn's own scores on made-up answers, so the browser code can be tested without private data.
    picks = np.random.default_rng(SEED).choice(len(every), 500, replace=False)
    check = [{'answers': every[i].tolist(), 'score': round(float(expected[i]), 7)} for i in picks]
    (args.out.parent/'model-check.json').write_text(json.dumps(check, separators=(',', ':'))+'\n', encoding='utf-8', newline='\n')
    print(f'Recipe reproduced: {selected}')
    print(f'Checked {len(every):,} answer combinations against scikit-learn; largest difference {np.abs(got-expected).max():.1e}')
    print(f'Forest warns on {np.mean(got >= RECIPE["threshold"]):.1%} of combinations; workload warns at {result["workload"]["warns_at"]}')
    print(f'Wrote {args.out} ({args.out.stat().st_size/1024:.0f} KB)')


if __name__ == '__main__':
    main()
