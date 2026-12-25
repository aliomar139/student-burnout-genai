import { evaluate } from './score.js';

const HIGH = 17;
const STUDENTS = 97;
const EXAMPLE = {
  financial_strain: 3, ai_frequency: 4, ai_dependence: 2, ai_offloading: 2,
  study_hours_code: 2, workload: 4, sleep_duration_code: 3, university_support: 4,
};
const $ = (id) => document.getElementById(id);
const form = $('questions');
const result = $('result');
const level = $('level');

async function load(name) {
  const response = await fetch(name);
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response.json();
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function card(title, warning, precision) {
  const node = element('div', warning ? 'warning' : '');
  node.append(
    element('p', '', title),
    element('p', 'verdict', warning ? 'Warning' : 'No warning'),
    element('p', 'detail', `In testing, about ${Math.round(precision * 100)} of 100 warnings were right`),
  );
  return node;
}

function showResult(model) {
  const given = new FormData(form);
  const answers = model.questions.map(({ name }) => Number(given.get(name)));
  const done = answers.filter(Boolean).length;
  if (done < answers.length) {
    result.replaceChildren(element('p', '', `${done} of ${answers.length} answered. Both results appear when you finish.`));
    return;
  }
  const { forest, workload } = evaluate(model, answers);
  const tested = model.cross_validation;
  result.replaceChildren(
    card('Eight-question model', forest.warning, tested.selected_rf.precision),
    card('Workload question alone', workload.warning, tested.workload_logistic.precision),
  );
}

// The 17 dots in the middle stand for high scorers. Which dot changes first is arbitrary.
function drawDots() {
  const dots = Array.from({ length: STUDENTS }, (_, i) => {
    const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    const radius = 18.6 * Math.sqrt(i + 0.5);
    const angle = i * 2.39996;
    dot.setAttribute('cx', (200 + radius * Math.cos(angle)).toFixed(1));
    dot.setAttribute('cy', (200 + radius * Math.sin(angle)).toFixed(1));
    dot.setAttribute('r', i < HIGH ? 7 : 5);
    return dot;
  });
  $('dots').replaceChildren(...dots);
  return dots;
}

function showLevel(dots, tradeoff) {
  const [found, mistaken] = tradeoff[100 - level.value].map(Math.round);
  const others = STUDENTS - HIGH;
  dots.forEach((dot, i) => {
    if (i < HIGH) dot.setAttribute('class', i < found ? 'found' : 'missed');
    else dot.setAttribute('class', ((i - HIGH) * 37) % others < mistaken ? 'false' : 'rest');
  });
  const text = `About ${found} of ${HIGH} high scorers found, and ${mistaken} of ${others} other students flagged by mistake`;
  $('counts').textContent = text;
  level.setAttribute('aria-valuetext', text);
}

async function start() {
  const dots = drawDots();
  const buttons = [$('example'), $('clear')];
  buttons.forEach((button) => { button.disabled = true; });
  result.replaceChildren(element('p', '', 'Loading the models'));

  try {
    const tradeoff = await load('tradeoff.json');
    level.disabled = false;
    level.addEventListener('input', () => showLevel(dots, tradeoff));
    showLevel(dots, tradeoff);
  } catch {
    $('counts').textContent = 'The study results did not load. Reload the page to try again.';
  }

  try {
    const model = await load('model.json');
    buttons.forEach((button) => { button.disabled = false; });
    form.addEventListener('change', () => showResult(model));
    form.addEventListener('submit', (event) => event.preventDefault());
    $('example').addEventListener('click', () => {
      for (const [name, value] of Object.entries(EXAMPLE)) form.elements[name].value = value;
      showResult(model);
      result.closest('aside').scrollIntoView({ block: 'nearest' });
    });
    $('clear').addEventListener('click', () => { form.reset(); showResult(model); });
    showResult(model);
  } catch {
    result.replaceChildren(element('p', '', 'The models did not load. Reload the page to try again.'));
  }
}

start();
