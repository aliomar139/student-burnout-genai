// Reads the rules in model.json. A number is a leaf score; a split is
// [question index, answers that go left, left rule, right rule].

export function checkAnswers(model, answers) {
  if (!Array.isArray(answers) || answers.length !== model.questions.length) {
    throw new RangeError(`Expected ${model.questions.length} answers.`);
  }
  model.questions.forEach((question, i) => {
    if (!question.answers.includes(answers[i])) {
      throw new RangeError(`Invalid answer for ${question.name}: ${answers[i]}`);
    }
  });
}

function follow(rule, answers) {
  while (Array.isArray(rule)) {
    const [question, left, yes, no] = rule;
    rule = left.includes(answers[question]) ? yes : no;
  }
  return rule;
}

// Returns each model's warning. The forest score is not a probability of burnout.
export function evaluate(model, answers) {
  checkAnswers(model, answers);
  const { trees, threshold } = model.forest;
  const score = trees.reduce((sum, tree) => sum + follow(tree, answers), 0) / trees.length;
  const workload = answers[model.questions.findIndex((q) => q.name === 'workload')];
  return {
    forest: { score, warning: score >= threshold },
    workload: { warning: model.workload.warns_at.includes(workload) },
  };
}
