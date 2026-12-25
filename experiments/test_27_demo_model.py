"""Check the published demo model without the private data."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT/'demo/model.json').read_text(encoding='utf-8'))


class DemoModelTests(unittest.TestCase):
    def test_only_expected_fields_are_published(self):
        self.assertEqual(set(MODEL), {'note', 'questions', 'forest', 'workload', 'cross_validation'})
        self.assertEqual(set(MODEL['forest']), {'threshold', 'trees'})
        self.assertEqual(set(MODEL['workload']), {'warns_at'})
        self.assertTrue(all(set(q) == {'name', 'answers'} for q in MODEL['questions']))

    def test_trees_are_shallow_rules_over_known_answers(self):
        def depth(rule):
            if not isinstance(rule, list):
                self.assertTrue(0 <= rule <= 1)
                return 0
            question, left, yes, no = rule
            allowed = MODEL['questions'][question]['answers']
            self.assertTrue(set(left) < set(allowed) and left)
            return 1+max(depth(yes), depth(no))
        self.assertEqual(len(MODEL['forest']['trees']), 100)
        self.assertLessEqual(max(depth(tree) for tree in MODEL['forest']['trees']), 3)

    def test_figures_match_the_published_comparison(self):
        import csv
        with (ROOT/'results/25-model-comparison-summary.csv').open(encoding='utf-8') as handle:
            rows = {row['method']: row for row in csv.DictReader(handle)}
        for method in ['selected_rf', 'workload_logistic']:
            for key, value in MODEL['cross_validation'][method].items():
                self.assertAlmostEqual(value, float(rows[method][key]), places=4)


if __name__ == '__main__':
    unittest.main()
