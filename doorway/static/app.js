import * as api from './api.js';
import { esc, furniture, shop } from './street.js';

const $ = id => document.getElementById(id);
const OUTCOMES = { interested: 'Interested', later: 'Come back later', no: 'Not interested', closed: 'Nobody there' };
const calm = matchMedia('(prefers-reduced-motion: reduce)');

let all = [];        // every business, straight from the server
let shown = [];      // the ones that match the filters, in order
let current = null;  // id of the open door
let extras = { ai: false, photos: false };
let busy = new Set(); // ids being checked right now
let form = '';       // which form is open in the detail panel: '', 'visit' or 'edit'

// -- order ------------------------------------------------------------------

const byRank = (a, b) => a.group - b.group || b.score - a.score || b.outdated - a.outdated
  || b.reviews - a.reviews || a.name.localeCompare(b.name);
const ORDERS = {
  rank: byRank,
  established: (a, b) => b.established - a.established || byRank(a, b),
  outdated: (a, b) => b.outdated - a.outdated || byRank(a, b),
  name: (a, b) => a.name.localeCompare(b.name),
};
const SHOWS = {
  all: () => true,
  todo: b => !b.visits.length,
  visited: b => b.visits.length > 0,
  look: b => !b.verdict,
};

function arrange() {
  const q = $('q').value.trim().toLowerCase();
  shown = all
    .filter(b => `${b.name} ${b.trade}`.toLowerCase().includes(q) && SHOWS[$('show').value](b))
    .sort(ORDERS[$('order').value]);
  if (!shown.some(b => b.id === current)) {
    current = shown[0]?.id ?? null;
    form = '';
  }
}

// -- drawing ----------------------------------------------------------------

const dots = (n, side) => `<span class="dots ${side}" aria-hidden="true">${[1, 2, 3, 4, 5]
  .map(i => `<i class="${i <= n ? 'on' : ''}"></i>`).join('')}</span>`;

function status(b) {
  if (busy.has(b.id)) return b.website ? 'Reading the website…' : 'Working out the score…';
  if (b.visits.length) return `${OUTCOMES[b.visits[0].outcome]}, ${day(b.visits[0].day)}`;
  if (b.verdict) return `You said it looks ${b.verdict}`;
  if (b.state === 'waiting') return 'Not checked yet';
  if (b.problem) return 'Needs your eyes';
  return b.trade || site(b) || 'No website';
}

const site = b => b.website.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, '');
const day = iso => new Date(iso + 'T12:00').toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
const link = url => /^(https?:\/\/|sites\/)/i.test(url) ? esc(url) : '#';
// A site nobody could read isn't a zero. It's a question mark until you look.
const scored = b => Boolean(b.verdict) || (b.state === 'checked' && !b.problem) || b.ai_score !== null;

function draw() {
  arrange();
  const empty = !all.length;
  document.body.classList.toggle('empty', empty);
  $('welcome').hidden = !empty;
  $('board').hidden = empty;
  $('tools').hidden = empty;
  $('street').innerHTML = shown.map((b, i) => `${furniture(i)}<button type="button" class="shop${b.group >= 2 ? ' done' : ''}" id="shop-${b.id}"
    data-open="${b.id}" aria-label="${esc(b.name)}, number ${i + 1}${scored(b) ? `, score ${b.score}` : ''}">${shop(b)}<span class="rank">${i + 1}</span></button>`).join('');
  $('list').innerHTML = shown.map((b, i) => `<li><button type="button" id="row-${b.id}" data-open="${b.id}">
    <span class="place">${i + 1}</span><span><b>${esc(b.name)}</b><small>${esc(status(b))}</small></span>
    <span>${dots(b.established, 'e')}${dots(b.outdated, 'o')}</span><span class="pts">${scored(b) ? b.score : '?'}</span></button></li>`).join('')
    || '<li class="none">No business matches. Try a different search or filter.</li>';
  $('count').textContent = all.length === 1 ? '1 business' : `${all.length} businesses`;
  drawDetail();
}

function drawDetail() {
  for (const el of document.querySelectorAll('[data-open]')) el.setAttribute('aria-pressed', +el.dataset.open === current);
  const b = all.find(x => x.id === current);
  if (!b) { $('detail').innerHTML = ''; return; }
  const place = shown.indexOf(b) + 1;
  const found = side => b.findings.filter(f => f.side === side)
    .map(f => `<li>${esc(f.title)}<span>${esc(f.seen)}${f.points ? '' : '. A small clue, so it doesn’t count alone'}</span></li>`).join('');
  const reading = busy.has(b.id);

  let evidence;
  if (reading) evidence = `<p class="notice" role="status">${b.website ? 'Reading the website. This can take a few seconds.' : 'Working out the score.'}</p>`;
  else if (b.state === 'waiting') evidence = `<p class="notice">Not checked yet. <button type="button" class="textual" id="check" data-do="check">Check it now</button></p>`;
  else evidence = `${b.problem ? `<p class="notice">${esc(b.problem)}</p>` : ''}
    <div class="two"><div><h3>Established <span>${b.established}/5</span></h3>${dots(b.established, 'e')}
      <ul>${found('established') || `<li class="quiet">No clues on the page, so this starts at 1. If you know more, <button type="button" class="textual" data-do="edit">add it</button>.</li>`}</ul></div>
    <div><h3>Outdated site <span>${scored(b) ? `${b.outdated}/5` : 'Not known'}</span></h3>${dots(b.outdated, 'o')}
      <ul>${b.verdict ? `<li>You said it looks ${b.verdict}<span>${b.verdict === 'fine' ? 'That sets this to 0' : 'That counts for at least 4'}</span></li>` : ''}${
      b.ai_score === null ? '' : `<li>The AI gave its looks ${b.ai_score}/5<span>${b.ai_reasons.map(esc).join('. ')}</span></li>`}${
      found('outdated') || (b.problem || b.ai_score !== null || b.verdict ? '' : '<li class="quiet">The code gives nothing away. Only a look can tell.</li>')}</ul></div></div>
    ${b.ai_note ? `<p class="small">No AI look: ${esc(b.ai_note)}</p>` : ''}`;

  $('detail').innerHTML = `
  <div class="title"><div><h2 id="name" tabindex="-1">${esc(b.name)}</h2>
    <p class="sub">${[b.trade && esc(b.trade), b.website && `<a href="${link(b.preview || b.website)}" target="_blank" rel="noopener noreferrer">${esc(site(b))}</a>`].filter(Boolean).join(', ') || 'No website'}</p></div>
    ${b.state !== 'waiting' || scored(b) ? `<p class="big"><b>${scored(b) ? b.score : '?'}</b><span>number ${place}<br>on your street</span></p>` : ''}</div>
  ${evidence}
  ${reading || !b.website ? '' : `<div class="look">${b.photo ? `<a class="photo" href="${link(b.preview || b.website)}" target="_blank" rel="noopener noreferrer"><img src="${esc(b.photo)}?${esc(b.checked_on)}" alt="${esc(b.name)}'s homepage" width="1280" height="900"></a>` : ''}
    <div><p><b>Does it look dated to you?</b> Your answer beats the score. Dated moves it to the front, fine moves it back.</p>
    <div class="row">${[['dated', 'It looks dated'], ['fine', 'It looks fine']].map(([v, label]) =>
      `<button type="button" class="button" id="say-${v}" data-say="${v}" aria-pressed="${b.verdict === v}">${label}</button>`).join('')}</div></div></div>`}
  <div class="visits"><div class="title"><h3>Visits</h3>${form === 'visit' ? '' : '<button type="button" class="button" id="log" data-do="visit">Log a visit</button>'}</div>
  ${form === 'visit' ? visitForm() : ''}
  ${b.visits.length ? `<ul>${b.visits.map(v => `<li><b class="tag ${v.outcome}">${OUTCOMES[v.outcome]}</b> ${day(v.day)}${v.spoke_to ? `, spoke to ${esc(v.spoke_to)}` : ''}
    <button type="button" class="textual" data-unvisit="${v.id}" aria-label="Remove the visit on ${day(v.day)}">Remove</button>${v.notes ? `<span>${esc(v.notes)}</span>` : ''}</li>`).join('')}</ul>`
    : form === 'visit' ? '' : '<p class="small">You haven’t knocked on this door yet.</p>'}</div>
  ${form === 'edit' ? editForm(b) : `<div class="row foot"><button type="button" class="textual" id="edit" data-do="edit">Edit details</button>${
    b.website && !reading && b.state !== 'waiting' ? '<button type="button" class="textual" id="again" data-do="check">Check again</button>' : ''}
    <button type="button" class="textual" id="remove" data-do="remove">Remove business</button></div>`}`;
}

function visitForm() {
  const now = new Date();
  const today = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  return `<form id="visit-form" class="panel"><fieldset><legend>How did it go?</legend><div class="row">${Object.entries(OUTCOMES).map(([k, label], i) =>
    `<label class="choice"><input type="radio" name="outcome" value="${k}" required${i ? '' : ' autofocus'}><span>${label}</span></label>`).join('')}</div></fieldset>
    <div class="fields"><label>Day<input type="date" name="day" value="${today}" max="${today}" required></label>
    <label>Who you spoke to<input name="spoke_to" maxlength="200" autocomplete="off"></label></div>
    <label>Notes<textarea name="notes" rows="3" maxlength="2000"></textarea></label>
    <div class="row"><button class="button solid">Save visit</button><button type="button" class="button" data-do="close">Cancel</button></div></form>`;
}

function editForm(b) {
  const field = (label, name, extra = '') => `<label>${label}<input name="${name}" value="${esc(b[name] || '')}" autocomplete="off" ${extra}></label>`;
  return `<form id="edit-form" class="panel"><div class="fields">${field('Name', 'name', 'required maxlength="200"')}${field('Trade', 'trade', 'maxlength="200"')}
    ${field('Website', 'website', 'maxlength="200" inputmode="url" class="wide"')}${field('Google reviews', 'reviews', 'inputmode="numeric" pattern="[0-9,]*" title="A number"')}
    ${field('Years open', 'years', 'inputmode="numeric" pattern="[0-9]*" title="A number"')}</div>
    <div class="row"><button class="button solid">Save</button><button type="button" class="button" data-do="close">Cancel</button></div></form>`;
}

// -- changing things --------------------------------------------------------

function replace(b) {
  const i = all.findIndex(x => x.id === b.id);
  if (i >= 0) all[i] = b;
}

let hiding;
function say(message, bad = false) {
  $('toast').textContent = message;
  $('toast').className = bad ? 'bad on' : 'on';
  clearTimeout(hiding);
  hiding = setTimeout(() => { $('toast').className = ''; }, bad ? 7000 : 3500);
}

/** Redraw, then put the keyboard focus back where it was. */
function redraw(focus) {
  const id = focus || document.activeElement?.id;
  const left = $('street').scrollLeft;
  const place = () => shown.findIndex(b => b.id === current);
  const before = place();
  draw();
  $('street').scrollLeft = left;
  if (place() !== before) follow(); // the open door moved, so go along with it
  if (id && document.activeElement?.id !== id) $(id)?.focus({ preventScroll: true });
}

function follow() {
  const street = $('street'), door = $(`shop-${current}`);
  if (door) street.scrollTo({ left: door.offsetLeft - (street.clientWidth - door.offsetWidth) / 2, behavior: calm.matches ? 'auto' : 'smooth' });
}

function open(id, from) {
  current = id;
  form = '';
  drawDetail();
  follow();
  if (from && matchMedia('(max-width: 860px)').matches) {
    $('detail').scrollIntoView({ behavior: calm.matches ? 'auto' : 'smooth', block: 'start' });
    $('name').focus({ preventScroll: true });
  }
}

/** The demo's "check a real website" box: say where the site landed, and go and look at it. */
function land(id) {
  const b = all.find(x => x.id === id);
  if (!b || current !== id) return;
  say(!scored(b) ? `${b.name} has no score yet. The reason is on its card.` : `${b.name} scores ${b.score} and is number ${shown.indexOf(b) + 1} on your street.`);
  const street = $('street'), door = $(`shop-${id}`), phone = matchMedia('(max-width: 860px)').matches;
  if (door) street.scrollTo({ left: door.offsetLeft - (street.clientWidth - door.offsetWidth) / 2, behavior: 'instant' });
  (phone ? $('detail') : street).scrollIntoView({ behavior: calm.matches ? 'auto' : 'smooth', block: 'start' });
  $('name').focus({ preventScroll: true });
}

async function check(ids) {
  // One at a time: it's kinder to the sites, and the street fills in as you watch.
  let done = 0;
  for (const id of ids) {
    if (!all.some(b => b.id === id)) continue;
    busy.add(id);
    if (ids.length > 1) say(`Checking ${++done} of ${ids.length}: ${all.find(b => b.id === id).name}`);
    if (!form) redraw();
    try { replace(await api.check(id)); } catch (e) { say(e.message, true); }
    busy.delete(id);
    if (!form) redraw();
  }
  if (ids.length > 1) say(`Done. ${ids.length} businesses checked.`);
  if (!form) redraw();
}

const attempt = async work => { try { return await work(); } catch (e) { say(e.message, true); return null; } };

const actions = {
  check: b => check([b.id]),
  visit: () => { form = 'visit'; drawDetail(); $('visit-form').querySelector('input').focus(); },
  edit: () => { form = 'edit'; drawDetail(); $('edit-form').querySelector('input').focus(); },
  close: () => { const back = form === 'visit' ? 'log' : 'edit'; form = ''; redraw(back); },
  remove: b => { $('sure-name').textContent = b.name; $('sure').returnValue = ''; $('sure').showModal(); },
};

document.addEventListener('click', async e => {
  const el = e.target.closest('[data-open],[data-do],[data-say],[data-unvisit]');
  if (!el) return;
  const b = all.find(x => x.id === current);
  if (el.dataset.open) open(+el.dataset.open, el.closest('#list') ? 'list' : 'street');
  else if (el.dataset.do) actions[el.dataset.do](b);
  else if (el.dataset.say) {
    const verdict = b.verdict === el.dataset.say ? '' : el.dataset.say;
    const now = await attempt(() => api.edit(b.id, { verdict }));
    if (now) { replace(now); redraw(el.id); say(verdict ? `${b.name} is now number ${shown.indexOf(now) + 1}.` : 'Your answer is cleared.'); }
  } else if (el.dataset.unvisit) {
    const now = await attempt(() => api.removeVisit(b.id, el.dataset.unvisit));
    if (now) { replace(now); redraw('log'); say('Visit removed.'); }
  }
});

document.addEventListener('submit', async e => {
  if (!['visit-form', 'edit-form', 'one-form', 'list-form', 'try-form'].includes(e.target.id)) return;
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.target));
  const button = e.target.querySelector('.solid');
  button.disabled = true;
  const id = current;
  if (e.target.id === 'visit-form') {
    const now = await attempt(() => api.addVisit(id, data));
    if (now) { replace(now); form = ''; redraw('log'); say('Visit saved.'); }
  } else if (e.target.id === 'edit-form') {
    const now = await attempt(() => api.edit(id, data));
    if (now) { replace(now); form = ''; redraw('edit'); say('Saved.'); if (now.state === 'waiting') check([id]); }
  } else {
    const done = await attempt(() => api.add(data));
    if (done) {
      if ($('add').open) $('add').close();
      e.target.reset();
      await load();
      if (done.added.length || done.there) for (const i of ['q', 'show', 'order']) $(i).value = { q: '', show: 'all', order: 'rank' }[i];
      if (done.added.length) {
        current = done.added[0];
        draw();
        open(current);
        const twice = (done.skipped ? ` ${done.skipped} already on your street.` : '')
          + (done.left_out ? ` ${done.left_out} didn’t fit. Add up to 200 at a time, 1,000 in all.` : '');
        say(`Added ${done.added.length}.${twice}`);
        const checked = check(done.added);
        if (e.target.id === 'try-form') { await checked; land(done.added[0]); }
      } else if (e.target.id === 'try-form' && done.there) {
        current = done.there;
        draw();
        open(current);
        land(done.there);
      } else say(done.left_out ? 'Your street is full at 1,000 businesses. Remove some first.' : 'Already on your street.');
    }
  }
  button.disabled = false;
});

$('sure').addEventListener('close', async () => {
  if ($('sure').returnValue !== 'yes') return $('remove')?.focus();
  const b = all.find(x => x.id === current);
  if (await attempt(() => api.remove(b.id))) {
    all = all.filter(x => x !== b);
    draw();
    say(`${b.name} is off your street.`);
    $('name')?.focus({ preventScroll: true });
  }
});

for (const el of document.querySelectorAll('[data-add]')) el.addEventListener('click', () => { tab('one'); $('add').showModal(); });
for (const el of document.querySelectorAll('dialog')) el.addEventListener('click', e => { if (e.target === el || e.target.closest('[data-close]')) el.close(); });

function tab(which) {
  for (const name of ['one', 'list']) {
    $(`tab-${name}`).setAttribute('aria-selected', name === which);
    $(`tab-${name}`).tabIndex = name === which ? 0 : -1;
    $(`${name}-form`).hidden = name !== which;
  }
}
for (const name of ['one', 'list']) $(`tab-${name}`).addEventListener('click', () => tab(name));
$('tabs').addEventListener('keydown', e => {
  if (!['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
  const next = $('list-form').hidden ? 'list' : 'one';
  tab(next);
  $(`tab-${next}`).focus();
});
$('file').addEventListener('change', async () => {
  const file = $('file').files[0];
  if (!file) return;
  if (file.size > 500_000) say('That file is too big. Try 200 businesses at a time.', true);
  else $('rows').value = await file.text();
  $('file').value = '';
});

for (const id of ['q', 'show', 'order']) {
  $(id).addEventListener('input', () => { current = null; draw(); $('street').scrollLeft = 0; });
}

const night = $('night');
function setNight(on) {
  document.documentElement.classList.toggle('night', on);
  night.setAttribute('aria-pressed', on);
  try { localStorage.setItem('doorway-night', on ? '1' : '0'); } catch { /* private window */ }
}
night.addEventListener('click', () => setNight(!document.documentElement.classList.contains('night')));
let saved = null;
try { saved = localStorage.getItem('doorway-night'); } catch { /* private window */ }
setNight(saved ? saved === '1' : matchMedia('(prefers-color-scheme: dark)').matches);

async function load() {
  const answer = await attempt(api.street);
  if (answer) { all = answer.businesses; extras = { ai: answer.ai, photos: answer.photos }; }
  $('extras').textContent = api.demo ? '' : extras.ai ? 'The AI look is on.' : extras.photos
    ? 'The AI look is off. A free Gemini key turns it on.' : '';
}

$('reset')?.addEventListener('click', async () => { api.reset(); current = null; form = ''; await load(); draw(); say('Back to the start.'); });

await load();
draw();
const waiting = all.filter(b => b.state === 'waiting').map(b => b.id);
if (waiting.length) check(waiting);
