// The live demo's stand-in for static/api.js. There is no server: everything lives in
// this browser. The scores come from the real checks, run on invented homepages when
// the demo was built (see demo/build.py).

import { businesses, spares, version } from './data.js';

export const demo = true;
const KEY = `doorway-demo-${version}`;
const wait = ms => new Promise(done => setTimeout(done, ms));
const daysAgo = n => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);

const fresh = () => ({
  next: 100,
  items: businesses.map((b, i) => ({ ...b, id: i + 1, verdict: '', visits: (b.visits || []).map(v => ({ ...v, day: daysAgo(v.ago) })) })),
});
let state = null;
try { state = JSON.parse(localStorage.getItem(KEY)); } catch { /* private window */ }
state ||= fresh();

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* private window */ }
}
export function reset() { state = fresh(); save(); }

const find = id => state.items.find(b => b.id === id);
const number = text => +String(text || '').replace(/\D/g, '').slice(0, 6);

// The same rules as doorway/ranking.py and find_established() in doorway/checks.py.
function finished(b) {
  const found = b.findings.filter(f => f.seen !== 'You entered this number' && !f.seen.startsWith('You entered '));
  const has = code => found.find(f => f.code === code);
  const typed = (code, value, levels, title, seen) => {
    const points = value >= levels[1] ? 2 : value >= levels[0] ? 1 : 0;
    if (points > (has(code)?.points || 0)) {
      if (has(code)) found.splice(found.indexOf(has(code)), 1);
      found.unshift({ side: 'established', code, points, title, seen });
    }
  };
  typed('years', b.years, [10, 20], `Open about ${b.years} years`, `You entered ${b.years} years`);
  typed('reviews', b.reviews, [100, 300], `${b.reviews.toLocaleString('en')} reviews`, 'You entered this number');
  const points = found.filter(f => f.side === 'established').reduce((sum, f) => sum + f.points, 0);
  const established = b.state === 'waiting' ? 1 : Math.min(5, Math.floor(1.5 + points));
  const outdated = b.verdict === 'fine' ? 0 : b.verdict === 'dated' ? Math.max(4, b.code_outdated) : b.code_outdated;
  const last = b.visits[0]?.outcome;
  return {
    ...b, findings: found, established, outdated, score: established * outdated,
    group: last && last !== 'later' && last !== 'closed' ? 3 : { dated: 0, '': 1, fine: 2 }[b.verdict],
  };
}

const blank = { trade: '', reviews: 0, years: 0, state: 'waiting', problem: '', code_outdated: 0, checked_on: '', ai_score: null, ai_reasons: [], ai_note: '', verdict: '', findings: [], visits: [], photo: '', website: '' };

export const street = async () => ({ businesses: state.items.map(finished), ai: false, photos: false });

export async function add(data) {
  const rows = 'list' in data
    ? data.list.split('\n').map(line => line.split(/[,\t]/).map(s => s.trim())).filter(r => r[0]).slice(0, 50).map(([name, website = '']) => ({ name, website }))
    : [{ name: data.name.trim() || data.website.trim(), website: data.website.trim(), trade: data.trade.trim(), reviews: number(data.reviews), years: number(data.years) }];
  if (!rows.length || !rows[0].name) throw new Error('Type a name or a website.');
  const added = [];
  for (const row of rows) {
    if (state.items.some(b => b.name.toLowerCase() === row.name.toLowerCase())) continue;
    const spare = spares.find(s => s.name === row.name);
    const b = { ...blank, ...row, ...(spare && { trade: spare.trade, website: spare.website, preview: spare.preview }), id: state.next++ };
    state.items.push(b);
    added.push(b.id);
  }
  save();
  return { added, skipped: rows.length - added.length };
}

export async function check(id) {
  await wait(900);
  const b = find(id);
  const known = [...businesses, ...spares].find(s => s.name === b.name && s.website === b.website);
  if (known) Object.assign(b, { findings: known.findings, code_outdated: known.code_outdated, photo: known.photo, problem: '', state: 'checked' });
  else if (b.website) Object.assign(b, { findings: [], code_outdated: 0, photo: '', state: 'failed', problem: 'The demo can’t visit websites. The app you run yourself would read this one.' });
  else Object.assign(b, { code_outdated: 5, problem: '', state: 'checked', findings: [{ side: 'outdated', code: 'no_website', points: 5, title: 'No website', seen: 'You left the website blank' }] });
  save();
  return finished(b);
}

export async function edit(id, data) {
  const b = find(id);
  if ('name' in data && !data.name.trim()) throw new Error('The business needs a name.');
  for (const key of ['reviews', 'years']) if (key in data) data[key] = number(data[key]);
  if ('website' in data && data.website !== b.website) { b.state = 'waiting'; b.preview = ''; }
  Object.assign(b, data);
  save();
  return finished(b);
}

export async function remove(id) {
  state.items = state.items.filter(b => b.id !== id);
  save();
  return { ok: true };
}

export async function addVisit(id, visit) {
  const b = find(id);
  b.visits = [{ ...visit, id: state.next++ }, ...b.visits].sort((x, y) => y.day.localeCompare(x.day));
  save();
  return finished(b);
}

export async function removeVisit(id, visit) {
  const b = find(id);
  b.visits = b.visits.filter(v => v.id !== +visit);
  save();
  return finished(b);
}
