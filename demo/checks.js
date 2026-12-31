// doorway/checks.py again, in JavaScript, so the live demo can score a real homepage in
// the visitor's browser. If you change a rule there, change it here too. Both gave the same
// answers on 152 saved pages when this was written.
//
// The page is only parsed, never shown: a DOMParser document runs no scripts and loads
// nothing.

const MAX_SCORE = 5, ENOUGH = 1;
const W = '[\\p{L}\\p{N}_]';           // Python's \w
const B = `(?:(?<=${W})(?!${W})|(?<!${W})(?=${W}))`; // Python's \b
/** A Python-style pattern: \w, \b and \d know accented letters. */
const re = (source, flags = 'iu') => new RegExp(source
  .replace(/\\b/g, B).replace(/\[\\w/g, '[\\p{L}\\p{N}_').replace(/\\w/g, W).replace(/ \/\/.*$/gm, ''), flags);
const all = (pattern, text) => [...text.matchAll(new RegExp(pattern.source, `${pattern.flags}g`))];
const squeeze = text => text.split(/[^\S\uFEFF]+/).filter(Boolean).join(' '); // Python keeps U+FEFF as a letter

function withoutComments(html) {
  let kept = '', at = 0, start;
  while ((start = html.indexOf('<!--', at)) >= 0) {
    const end = html.indexOf('-->', start + 4);
    if (end < 0) break;
    kept += html.startsWith('[if', start + 4) ? html.slice(at, end + 3) : html.slice(at, start);
    at = end + 3;
  }
  return kept + html.slice(at);
}

function words(node) {
  const out = [];
  const walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) out.push(walk.currentNode.data);
  return out.join(' ');
}

export function parse(html) {
  const tree = new DOMParser().parseFromString(html, 'text/html');
  const data = jsonLd(tree);
  const links = [...tree.querySelectorAll('a[href]')].map(a => a.getAttribute('href').trim());
  const title = squeeze(tree.querySelector('title')?.textContent || '');
  const readable = tree.cloneNode(true);
  for (const node of readable.querySelectorAll('script, style, noscript, template')) node.remove();
  const alts = [...readable.querySelectorAll('img[alt], area[alt]')].map(n => n.getAttribute('alt'));
  return {
    tree, data, links, title, low: withoutComments(html).toLowerCase(),
    text: squeeze([readable.body ? words(readable.body) : '', ...alts].join(' ')),
    meta: name => [...tree.querySelectorAll('meta')].find(m => (m.getAttribute('name') || '').toLowerCase() === name)?.getAttribute('content') || '',
  };
}

function jsonLd(tree) {
  const found = [], todo = [];
  for (const node of tree.querySelectorAll('script[type="application/ld+json"]')) {
    try { todo.push(JSON.parse(node.textContent)); } catch { /* not valid, so skip it */ }
  }
  while (todo.length) {
    const item = todo.pop();
    if (Array.isArray(item)) todo.push(...item);
    else if (item && typeof item === 'object') { found.push(item); todo.push(...Object.values(item)); }
  }
  return found;
}

// -- can the page be judged at all? -------------------------------------------

const PARKED = re('domain (?:is|may be|name is) (?:registered|for sale|parked)|buy this domain|this domain is registered|parked (?:free|domain)|website coming soon');
const BOT_WALL = re('checking your browser|verify (?:that )?you are (?:a )?human|just a moment\\.\\.\\.|enable javascript and cookies to continue|attention required');
const GAMBLING = re('\\b(?:slot gacor|situs (?:slot|judi)|judi online|togel|casino online|online casino|toto slot|bandar (?:slot|bola))\\b');

function findProblem(page) {
  if (all(GAMBLING, `${page.title} ${page.text}`).length >= 3) return 'The page is full of gambling words. The site may have been hacked, so open it with care.';
  if (BOT_WALL.test(`${page.title} ${page.text.slice(0, 600)}`) && page.text.length < 1500) return 'The site blocked the check, so look at it yourself.';
  if (page.text.length < 80) return 'The page has almost no readable text, so look at it yourself.';
  return '';
}

// -- established ----------------------------------------------------------------

const YEAR = '((?:18|19|20)\\d\\d)';
const SINCE = re(`\\b(?:since|est(?:\\.|ablished)?(?: in)?:?|founded(?: in)?|in business since|opened in|serving [\\w ,.'\\-]{2,40} since|desde(?: el)?|fundad[oa] en)\\s+${YEAR}\\b`);
const NOT_THE_BUSINESS = re('copyscape|dmca|member|accredited|licensed|certified|customer|client|reviewer|homeowner');
const YEARS = re('\\b(\\d{1,3})\\s*\\+?\\s*(?:years?|yrs?\\.?|años)\\s*(?:(?:(?:of|de|in)\\s+)?(?:(?!combined|old\\b)[\\w&\\-]+\\s+){0,3}?(experien\\w+|business|service|serving|tradition|excellence|trusted|combined|en el negocio))?');
const OVER_YEARS = re('\\b(?:over|more than|for|nearly|almost|past|last|más de|por)\\s+(?:the\\s+)?(?:past\\s+|last\\s+)?(\\d{1,3})\\s*\\+?\\s*(?:years|años)\\b(?!\\s+old|\\s+(?:limited\\s+)?warranty|\\s+guarantee)');

function yearsOpen(page, now) {
  let best = 0, seen = '';
  for (const item of page.data) {
    const m = String(item.foundingDate || '').match(new RegExp(`^${YEAR}`));
    if (m && now - m[1] > 0 && now - m[1] <= 200) { best = now - m[1]; seen = `Founded in ${m[1]}, in the page's business details`; }
  }
  for (const m of all(SINCE, page.text)) {
    const years = now - m[1];
    const around = page.text.slice(Math.max(0, m.index - 40), m.index + m[0].length + 40);
    if (best < years && years <= 200 && !NOT_THE_BUSINESS.test(around)) { best = years; seen = quote(page.text, m); }
  }
  if (best) return [best, seen];
  for (const pattern of [OVER_YEARS, YEARS]) {
    for (const m of all(pattern, page.text)) {
      if (pattern === YEARS && (!m[2] || m[2].toLowerCase() === 'combined')) continue;
      const end = m.index + m[0].length;
      if (best < +m[1] && +m[1] <= 150 && !page.text.slice(end, end + 25).toLowerCase().includes('combined')) { best = +m[1]; seen = quote(page.text, m); }
    }
  }
  return [best, seen];
}

const REVIEWS = re('\\b(\\d{1,3}(?:,\\d{3})+|\\d{2,5})\\s*\\+?\\s*(?:verified\\s+|google\\s+|five[\\- ]star\\s+|5[\\- ]star\\s+|customer\\s+|happy\\s+)*(?:reviews|reseñas|opiniones)\\b');
const LOCATIONS = re('\\b(\\d{1,2})\\s+(?:convenient\\s+|local\\s+|area\\s+)?(?:locations|sucursales)\\b');
const BIG_JOBS = re('\\b(wholesale|al por mayor|catering(?! to\\b)|commercial (?:and|&) residential|residential (?:and|&) commercial)\\b');

function reviewCount(page) {
  const counts = all(REVIEWS, page.text).map(m => +m[1].replaceAll(',', ''));
  for (const { aggregateRating: rating } of page.data) {
    if (rating && typeof rating === 'object' && !Array.isArray(rating)) {
      for (const key of ['reviewCount', 'ratingCount']) counts.push(+String(rating[key] || '').replace(/\D/g, '').slice(0, 7));
    }
  }
  return Math.max(0, ...counts);
}

function findEstablished(page, now) {
  const found = [], add = (code, points, title, seen) => found.push({ side: 'established', code, points, title, seen });
  const [years, seen] = yearsOpen(page, now);
  if (years >= 10) add('years', years >= 20 ? 2 : 1, `Open about ${years} years`, seen);
  const count = reviewCount(page);
  if (count >= 100) add('reviews', count >= 300 ? 2 : 1, `${count.toLocaleString('en')} reviews`, 'Shown on the site');
  const places = Math.max(0, ...all(LOCATIONS, page.text).map(m => +m[1]));
  if (places >= 3) add('locations', 1, `${places} locations`, 'The page says so');
  const ads = Object.entries({ Meta: ['connect.facebook.net', 'facebook.com/tr'], 'Google Ads': ['googleadservices.com', 'google_conversion_id', 'gtag/js?id=aw-'] })
    .filter(([, marks]) => marks.some(m => page.low.includes(m))).map(([name]) => name);
  if (ads.length) add('ads', 1, 'Set up to pay for ads', `${ads.join(' and ')} ad tracking on the page`);
  const m = page.text.match(BIG_JOBS);
  if (m) add('big_jobs', 0.5, 'Takes bigger orders or jobs', quote(page.text, m));
  return found;
}

// -- outdated -------------------------------------------------------------------

const OLD_TOOLS = ['frontpage', 'golive', 'iweb', 'netscape', 'microsoft word', 'dreamweaver', 'publisher', 'web page maker', 'coffeecup', 'homestead', 'muse', 'yahoo! sitebuilder', 'netobjects'];
const COPYRIGHT = re('(?:©|\\(c\\)|\\bcopyright\\b)[^.|]{0,60}');
const TRACKING = re('gtag/js|googletagmanager|gtm-[a-z0-9]{5}|google-analytics|connect\\.facebook\\.net|clarity\\.ms|hotjar|plausible\\.io|matomo|hs-scripts|analytics\\.tiktok|stats\\.wp\\.com|callrail|\\bg-[a-z0-9]{10}\\b', 'u');
const UNFINISHED = re('lorem ipsum|under construction|just another wordpress site|(?:fatal error|warning|notice|deprecated): .{5,200}? on line \\d+|add your (?:text|content) here|this is a paragraph\\. click');

function copyrightYear(text, now) {
  const years = all(COPYRIGHT, text).flatMap(m => all(re('\\b(?:19|20)\\d\\d\\b'), m[0]).map(y => +y[0]));
  return Math.max(0, ...years.filter(y => y <= now + 1));
}

function findOutdated(url, page, now, lastModified) {
  const found = [], add = (code, points, title, seen) => found.push({ side: 'outdated', code, points, title, seen });
  const viewport = page.meta('viewport').replaceAll(' ', '').toLowerCase();
  if (!viewport) add('phones', 2, 'Not built for phones', 'No phone layout setting on the page');
  else if (/width=\d/.test(viewport)) add('phones', 1.5, 'Not built for phones', `Fixed to a set width (${viewport.slice(0, 40)})`);

  if (!url.startsWith('https:')) add('https', 1, 'Not secure', 'The address starts with http, so browsers warn visitors');

  const generator = page.meta('generator');
  if (OLD_TOOLS.some(t => generator.toLowerCase().includes(t))) add('old_tool', 2, 'Made with a discontinued or very old tool', `The page names ${generator.slice(0, 50).trim()}`);

  const oldTags = ['font', 'center', 'marquee', 'frameset', 'blink', 'applet'].filter(t => page.tree.querySelector(t));
  const nested = page.tree.querySelectorAll('table table').length;
  if (oldTags.length || nested >= 2 || re('\\.swf\\b').test(page.low)) {
    const what = oldTags.map(t => `<${t}>`).join(', ') || (nested >= 2 ? 'tables inside tables' : 'Flash');
    add('old_code', nested >= 2 || oldTags.length >= 2 ? 2 : 0.5, 'Built the way sites were before 2010', `Uses ${what}`);
  }

  const year = copyrightYear(page.text, now);
  if (year && now - year >= 2) add('copyright', now - year >= 5 ? 2 : 1, 'Old copyright date', `The page still says ${year}`);
  else if (lastModified && now - lastModified >= 5) add('untouched', 1.5, 'Not updated in years', `The page file last changed in ${lastModified}`);

  const jquery = page.low.match(/jquery[/.\-@]*(?:min\.js\?ver=)?(1\.\d+)(?:\.\d+)?/);
  if (jquery) add('old_scripts', 1, 'Runs on very old code', `Loads jQuery ${jquery[1]}, from 2016 or earlier`);
  else if (page.low.includes('html5shiv') || page.low.includes('<!--[if lt ie')) add('old_scripts', 0.5, 'Built for browsers nobody uses', 'Has special code for old Internet Explorer');

  if (/['"]ua-\d{4,10}-\d{1,3}['"]/.test(page.low) && !re('\\bg-[a-z0-9]{8,12}\\b|gtm-', 'u').test(page.low)) add('dead_analytics', 1, 'Visitor counter stopped working', 'Its Google Analytics tag was shut off in 2023');
  if (page.low.includes('plus.google.com')) add('google_plus', 0.5, 'Links to a dead network', 'Links to Google+, which closed in 2019');

  const m = page.text.match(UNFINISHED);
  if (m) add('unfinished', 1.5, 'Unfinished or broken text on the page', quote(page.text, m));
  if (!page.low.includes('tel:')) add('no_tap_to_call', 0.5, 'No tap-to-call phone number', 'Phone visitors can\'t call with one tap');

  const count = page.text.split(' ').filter(Boolean).length, different = new Set(page.links).size;
  if (page.links.length && different <= 20 && count < 700) add('thin', 1, 'Very small site', `The homepage has ${count} words and ${different} different links`);
  if (!TRACKING.test(page.low)) add('no_tracking', 0.5, 'Nobody seems to be measuring visits', 'No common visitor counter or ad tag on the page');
  const contact = page.tree.querySelector('form') || page.links.some(h => h.toLowerCase().startsWith('mailto:'));
  if (!contact && !re('\\b(?:book|order|schedule|contact|quote|appointment)').test(page.text)) add('no_contact', 0.5, 'No way to write or book online', 'No form, email link or booking button found');
  return found;
}

function quote(text, m) {
  const start = Math.max(0, m.index - 25), end = Math.min(text.length, m.index + m[0].length + 25);
  let piece = text.slice(start, end);
  if (start) piece = piece.slice(piece.indexOf(' ') + 1);
  if (end < text.length && piece.includes(' ')) piece = piece.slice(0, piece.lastIndexOf(' '));
  return `“${piece.trim()}”`;
}

const total = (found, start = 0) => Math.min(MAX_SCORE, Math.floor(start + found.reduce((sum, f) => sum + f.points, 0) + 0.5));

/** The same answer as check() in checks.py. */
export function check(url, html, { lastModified = null, now = new Date().getFullYear() } = {}) {
  const page = parse(html);
  const established = findEstablished(page, now), problem = findProblem(page);
  const parked = !problem && page.text.length < 4000 && `${page.title} ${page.text.slice(0, 600)}`.match(PARKED);
  let outdated = problem ? [] : parked
    ? [{ side: 'outdated', code: 'parked', points: MAX_SCORE, title: 'Parked page, not a website', seen: parked[0] }]
    : findOutdated(url, page, now, lastModified);
  if (outdated.reduce((sum, f) => sum + f.points, 0) < ENOUGH) outdated = outdated.map(f => ({ ...f, points: 0 }));
  return { established: total(established, 1), outdated: total(outdated), findings: [...established, ...outdated], problem };
}
