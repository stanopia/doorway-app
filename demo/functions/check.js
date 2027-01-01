// The demo's only server code: it reads one public homepage and hands back the text, which
// the visitor's browser then scores with checks.js. Runs on Cloudflare Pages Functions.
//
// It's kept narrow so it can't be used as a general proxy: homepages only, asked for from
// the demo's own page, 10 a day per visitor and 300 a day in all. It follows robots.txt
// like the real app. The counts need a KV namespace bound as LIMITS; without it, it's off.

const AGENT = 'DoorwayBot/2.0';
const PER_VISITOR = 10, PER_DAY = 300, MAX_BYTES = 1_500_000, MAX_HOPS = 5, TIMEOUT = 12_000;

class Stop extends Error {
  constructor(message, kind = 'unread') { super(message); this.kind = kind; }
}

const reply = (data, status = 200) => Response.json(data, {
  status, headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' },
});

export async function onRequestPost({ request, env, waitUntil }) {
  const here = new URL(request.url);
  if (request.headers.get('Origin') !== here.origin) return reply({ kind: 'refused', problem: 'Use the demo page for this.' }, 403);
  if (!env.LIMITS) return reply({ kind: 'off', problem: 'Checking real websites is switched off right now. The app you run yourself can do it.' }, 503);
  try {
    const asked = await request.text();
    if (asked.length > 500) throw new Stop('That doesn’t look like a web address.');
    let url;
    try { ({ url } = JSON.parse(asked)); } catch { throw new Stop('That doesn’t look like a web address.'); }
    const start = homepage(url, here.hostname);

    const cache = caches.default, key = `${here.origin}/checked/${encodeURIComponent(start.href)}`;
    const kept = await cache.match(key);
    if (kept) return reply(await kept.json());

    await count(env.LIMITS, request.headers.get('CF-Connecting-IP') || 'unknown');
    let page;
    try { page = await read(start, here.hostname); } catch (why) {
      // Some old sites have no https at all.
      if (why.kind !== 'silent' || start.protocol !== 'https:') throw why;
      page = await read(new URL(`http://${start.host}/`), here.hostname);
    }
    waitUntil(cache.put(key, Response.json(page, { headers: { 'Cache-Control': 'max-age=3600' } })));
    return reply(page);
  } catch (why) {
    if (!(why instanceof Stop)) return reply({ kind: 'unread', problem: 'Something went wrong while reading that site.' });
    return reply({ kind: why.kind, problem: why.message }, why.kind === 'limit' ? 429 : 200);
  }
}

/** The front page of a public website, or a Stop that says what's wrong. */
export function homepage(text, own = '') {
  let url;
  try { url = new URL(/^[a-z][a-z0-9+.-]*:/i.test(text) && !/^[^/]+:\d/.test(text) ? text : `https://${text}`); } catch { throw new Stop('That doesn’t look like a web address.'); }
  const host = url.hostname.toLowerCase().replace(/\.$/, '');
  if (!/^https?:$/.test(url.protocol) || url.username || url.password || url.port) throw new Stop('That doesn’t look like a web address.');
  // A last part with a letter in it rules out every way of writing an IP address.
  if (!/^(?:[a-z0-9_-]+\.)+[a-z][a-z0-9-]*$/.test(host)) throw new Stop('That doesn’t look like a web address.');
  if (host === own || /\.(?:local|localhost|internal|intranet|lan|home|corp|test|invalid|onion|arpa)$/.test(host)) throw new Stop('That address isn’t on the public internet.');
  if (host.endsWith('.example')) throw new Stop('Addresses ending in .example are made up. Try a real one.');
  return new URL(`${url.protocol}//${host}/`);
}

/** One home gets a whole block of IPv6 addresses, so count the block (the first half). */
export function network(address) {
  if (!address.includes(':')) return address;
  const [start, end] = address.toLowerCase().split('::').map(part => part.split(':').filter(Boolean));
  const gap = end ? Array(Math.max(0, 8 - start.length - end.length)).fill('0') : [];
  return [...start, ...gap, ...(end || [])].slice(0, 4).map(part => part.replace(/^0+(?=.)/, '')).join(':');
}

async function count(store, address) {
  const today = new Date().toISOString().slice(0, 10), keep = { expirationTtl: 172_800 };
  let salt = await store.get(`salt:${today}`);
  if (!salt) { salt = crypto.randomUUID(); await store.put(`salt:${today}`, salt, keep); }
  // Only a scrambled form of the visitor's address is kept, and only for two days.
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(salt + network(address)));
  const visitor = `v:${today}:${[...new Uint8Array(digest)].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('')}`;
  const [mine, everyone] = (await Promise.all([store.get(visitor), store.get(`all:${today}`)])).map(Number);
  if (mine >= PER_VISITOR) throw new Stop(`That’s ${PER_VISITOR} sites today, the most this demo checks for one visitor. The app you run yourself has no limit.`, 'limit');
  if (everyone >= PER_DAY) throw new Stop('The demo has checked all the sites it can for today. Try tomorrow, or run the app yourself.', 'limit');
  await Promise.all([store.put(visitor, String(mine + 1), keep), store.put(`all:${today}`, String(everyone + 1), keep)]);
}

async function get(url, signal) {
  try {
    return await fetch(url, {
      redirect: 'manual', signal,
      headers: { 'User-Agent': AGENT, Accept: 'text/html,*/*;q=0.5', 'Accept-Language': 'en,es;q=0.8' },
    });
  } catch (why) {
    if (why.name === 'TimeoutError') throw new Stop('The site took too long to answer.');
    throw new Stop('Couldn’t connect to that site.', 'silent');
  }
}

async function read(url, own) {
  const signal = AbortSignal.timeout(TIMEOUT); // for the whole trip, redirects included
  const seen = new Set();
  for (let hop = 0; hop < MAX_HOPS; hop++) {
    if (!seen.has(url.origin)) {
      seen.add(url.origin);
      if (!await allowed(url, signal)) throw new Stop('The site’s robots.txt asks tools like this to stay out, so look at it yourself.');
    }
    const answer = await get(url, signal);
    const next = answer.headers.get('Location');
    if (answer.status >= 300 && answer.status < 400 && next) {
      try {
        url = new URL(next, url);
        homepage(url.href, own); // the same rules for every stop
      } catch { throw new Stop('The site sends visitors to an address this demo can’t open.'); }
      continue;
    }
    if (answer.status >= 520 && answer.status <= 530) throw new Stop('Couldn’t connect to that site.', 'silent');
    if ([401, 403, 429, 503].includes(answer.status)) throw new Stop('The site refused to be read by this demo. The app you run yourself may get further, or take a look yourself.');
    if ([404, 410].includes(answer.status)) throw new Stop('The website is gone (page not found).', 'gone');
    if (answer.status !== 200) throw new Stop(`The site answered with an error (${answer.status}).`);
    const type = answer.headers.get('Content-Type') || 'text/html';
    if (!type.includes('html')) throw new Stop('That address isn’t a web page.');
    const year = (answer.headers.get('Last-Modified') || '').match(/\b20\d\d\b/);
    return { kind: 'page', url: url.href, html: await text(answer, type), lastModified: year ? +year[0] : null };
  }
  throw new Stop('The site keeps redirecting in a loop.');
}

async function text(answer, type, limit = MAX_BYTES) {
  const parts = [];
  let size = 0;
  const reader = answer.body?.getReader();
  try {
    while (reader && size < limit) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value);
      size += value.length;
    }
  } catch { throw new Stop('The site took too long to answer.'); }
  reader?.cancel().catch(() => {});
  const bytes = new Uint8Array(Math.min(size, limit));
  let at = 0;
  for (const part of parts) { bytes.set(part.subarray(0, bytes.length - at), at); at += part.length; if (at >= bytes.length) break; }
  const named = type.match(/charset=["']?([\w-]+)/i)?.[1];
  try { return new TextDecoder(named || 'utf-8').decode(bytes); } catch { return new TextDecoder().decode(bytes); }
}

async function allowed(url, signal) {
  let answer;
  try { answer = await get(new URL('/robots.txt', url), signal); } catch { return true; }
  const type = answer.headers.get('Content-Type') || '';
  if (answer.status !== 200 || type.includes('html')) return true;
  return obeys(await text(answer, type, 200_000), url.pathname + url.search);
}

/** Do these robots.txt rules let DoorwayBot read this path? The longest matching rule wins. */
export function obeys(rules, path) {
  const groups = [];
  let group = null, naming = false;
  for (const line of rules.split(/\r?\n/)) {
    const [, name, value] = line.replace(/#.*/, '').match(/^\s*([\w-]+)\s*:\s*(.*?)\s*$/) || [];
    const key = name?.toLowerCase();
    if (key === 'user-agent') {
      if (!naming) groups.push(group = { agents: [], rules: [] });
      group.agents.push(value.toLowerCase());
      naming = true;
    } else if (key === 'allow' || key === 'disallow') {
      naming = false;
      if (group && value) group.rules.push({ ok: key === 'allow', value });
    }
  }
  const mine = groups.filter(g => g.agents.includes('doorwaybot'));
  const use = (mine.length ? mine : groups.filter(g => g.agents.includes('*'))).flatMap(g => g.rules);
  const fits = rule => matches(rule.value, path);
  const best = use.filter(fits).sort((a, b) => b.value.length - a.value.length || b.ok - a.ok)[0];
  return !best || best.ok;
}

/** robots.txt patterns have * and a closing $. Written without a regex, so no rule can be slow. */
function matches(pattern, path) {
  const ends = pattern.endsWith('$'), parts = (ends ? pattern.slice(0, -1) : pattern).split('*');
  if (!path.startsWith(parts[0])) return false;
  let at = parts[0].length;
  for (const part of parts.slice(1)) {
    const found = path.indexOf(part, at);
    if (found < 0) return false;
    at = found + part.length;
  }
  return !ends || at === path.length || (parts.length > 1 && path.endsWith(parts.at(-1)));
}
