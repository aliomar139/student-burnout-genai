import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { evaluate } from './score.js';

const read = (name) => JSON.parse(readFileSync(new URL(name, import.meta.url), 'utf8'));
const model = read('./model.json');
const checks = read('./model-check.json');

test('forest matches scikit-learn on 500 made-up answer sets', () => {
  assert.equal(checks.length, 500);
  for (const { answers, score } of checks) {
    const { forest } = evaluate(model, answers);
    assert.ok(Math.abs(forest.score - score) < 1e-5, `${answers}: ${forest.score} vs ${score}`);
    assert.equal(forest.warning, score >= model.forest.threshold);
  }
});

test('workload model looks at the workload answer only', () => {
  for (const { answers } of checks) {
    assert.equal(evaluate(model, answers).workload.warning, answers[0] >= 4);
  }
});

test('missing and invalid answers are rejected', () => {
  const good = checks[0].answers;
  assert.throws(() => evaluate(model, good.slice(1)), RangeError);
  assert.throws(() => evaluate(model, [9, ...good.slice(1)]), RangeError);
  assert.throws(() => evaluate(model, [null, ...good.slice(1)]), RangeError);
  assert.throws(() => evaluate(model, [String(good[0]), ...good.slice(1)]), RangeError);
});
