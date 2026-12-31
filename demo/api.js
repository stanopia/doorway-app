// The live demo's stand-in for static/api.js. There is no server: everything lives in
// this browser. The invented shops were scored by the real checks when the demo was built
// (see build.py). A real website is fetched by functions/check.js and scored here by checks.js.

import { check as score } from './checks.js';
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
  const found = b.findings.filter(f => !f.seen.startsWith('You entered '));
  const has = code => found.find(f => f.code === code);
  const typed = (code, value, levels, title, seen) => {
    const points = value >= levels[1] ? 2 : value >= levels[0] ? 1 : 0;
    if (points > (has(code)?.points || 0)) {
      if (has(code)) found.splice(found.indexOf(has(code)), 1);
      found.unshift({ side: 'established', code, points, title, seen });
    }
  };
  typed('years', b.years, [10, 20], `Open about ${b.years} years`, `You entered ${b.years} years`);
  const invented = businesses.some(s => s.name === b.name && s.reviews === b.reviews);
  typed('reviews', b.reviews, [100, 300], `${b.reviews.toLocaleString('en')} reviews`, invented ? 'Typed in by whoever added the shop' : 'You entered this number');
  const points = found.filter(f => f.side === 'established').reduce((sum, f) => sum + f.points, 0);
  const established = b.state === 'waiting' ? 1 : Math.min(5, Math.floor(1.5 + points));
  const outdated = b.verdict === 'fine' ? 0 : b.verdict === 'dated' ? Math.max(4, b.code_outdated) : b.code_outdated;
  const last = b.visits[0]?.outcome;
  return {
    ...b, findings: found, established, outdated, score: established * outdated,
    group: last && last !== 'later' && last !== 'closed' ? 3 : { dated: 0, '': 1, fine: 2 }[b.verdict],
  };
}

// "shop.com" becomes "https://shop.com", like clean_url() in doorway/reader.py.
function address(text) {
  const url = text.trim();
  if (!url) return '';
  const full = url.includes('://') ? url : `https://${url}`;
  if (!/^https?:\/\/[^\s/@]+\.[^\s/@]+(?:\/\S*)?$/i.test(full) || !/\.[^.\d][^.]*$/.test(full.split('/')[2])) throw new Error('That doesn’t look like a web address.');
  return full;
}
const nameFrom = url => url.replace(/^https?:\/\/(?:www\.)?/i, '').split(/[/:]/)[0].replace(/\.[^.]*$/, '').replace(/[-.]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
// The demo reads front pages only, so two pages of one site are the same place.
const siteOf = b => b.website.toLowerCase().replace(/^https?:\/\/(www\.)?/, '').split('/')[0];

const blank = { trade: '', reviews: 0, years: 0, state: 'waiting', problem: '', code_outdated: 0, checked_on: '', ai_score: null, ai_reasons: [], ai_note: '', verdict: '', findings: [], visits: [], photo: '', website: '' };

export const street = async () => ({ businesses: state.items.map(finished), ai: false, photos: false });

export async function add(data) {
  const rows = 'list' in data
    ? data.list.split('\n').map(line => line.split(/[,\t]/).map(s => s.trim())).filter(r => r[0]).slice(0, 50).map(([name, website = '']) => ({ name, website }))
    : [{ name: (data.name || '').trim(), website: address(data.website || ''), trade: (data.trade || '').trim(), reviews: number(data.reviews), years: number(data.years) }];
  for (const row of rows) {
    if (/^(?:[\w-]+\.)+[a-z]{2,}(?:\/\S*)?$/i.test(row.name) && !row.website) row.website = row.name;
    if (row.website && !row.website.includes('://')) row.website = `https://${row.website}`;
    if (!row.name || siteOf({ website: row.name }) === siteOf(row)) row.name = nameFrom(row.website);
  }
  if (!rows.length || !rows[0].name) throw new Error('Type a name or a website.');
  const added = [];
  let there;
  for (const row of rows) {
    const same = state.items.find(b => (row.website && siteOf(b) === siteOf(row)) || (b.name.toLowerCase() === row.name.toLowerCase() && !(b.website && row.website)));
    if (same) { there = same.id; continue; }
    const spare = spares.find(s => s.name === row.name);
    const b = { ...blank, ...row, ...(spare && { trade: spare.trade, website: spare.website, preview: spare.preview }), id: state.next++ };
    state.items.push(b);
    added.push(b.id);
  }
  save();
  return { added, there, skipped: rows.length - added.length };
}

export async function check(id) {
  const b = find(id);
  const known = [...businesses, ...spares].find(s => s.name === b.name && s.website === b.website);
  if (known || !b.website) await wait(900);
  if (known) Object.assign(b, { findings: known.findings, code_outdated: known.code_outdated, photo: known.photo, problem: '', state: 'checked' });
  else if (b.website) Object.assign(b, { photo: '', preview: '' }, await visit(b.website));
  else Object.assign(b, { code_outdated: 5, problem: '', state: 'checked', findings: [{ side: 'outdated', code: 'no_website', points: 5, title: 'No website', seen: 'You left the website blank' }] });
  save();
  return finished(b);
}

/** Fetch a real homepage through functions/check.js, then score it in this browser. */
async function visit(website) {
  let page;
  try {
    const answer = await fetch('check', { method: 'POST', body: JSON.stringify({ url: website }), headers: { 'Content-Type': 'application/json' } });
    page = await answer.json();
  } catch { page = { problem: 'The demo couldn’t check that site just now. Try again later.' }; }
  if (page.kind === 'gone') {
    return { state: 'checked', problem: '', code_outdated: 5, findings: [{ side: 'outdated', code: 'gone', points: 5, title: 'The website is gone', seen: 'The address answers with page not found' }] };
  }
  if (page.kind !== 'page') return { state: 'failed', problem: page.problem, code_outdated: 0, findings: [] };
  const result = score(page.url, page.html, { lastModified: page.lastModified });
  result.findings.sort((a, b) => b.points - a.points);
  return { state: 'checked', problem: result.problem, code_outdated: result.outdated, findings: result.findings };
}

export async function edit(id, data) {
  const b = find(id);
  if ('name' in data && !data.name.trim()) throw new Error('The business needs a name.');
  for (const key of ['reviews', 'years']) if (key in data) data[key] = number(data[key]);
  if ('website' in data) data.website = address(data.website);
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
