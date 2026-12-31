// Draws one shop as an SVG. Height shows how established a business is; wear shows
// how outdated its website is. Everything else is picked from the name, so a shop
// always looks the same.

const PAINTS = [ // wall, trim
  ['#f4a58a', '#b93220'], ['#f2cf6b', '#1f6f78'], ['#bcdcc9', '#2a6fa8'], ['#f6b8c4', '#9c2f5b'],
  ['#a9c7e8', '#d0602a'], ['#e3b7e0', '#5a3b8c'], ['#ffd98a', '#b5432a'], ['#d98b6a', '#2f5d50'],
  ['#a8dcd3', '#c2433a'], ['#cdb6f0', '#30477f'], ['#f7c6a3', '#3f7a5b'], ['#9fd3ee', '#7a2f2f'],
];
const W = 176, FLOOR = 300;

// What stands in the shop window, by trade. First match wins.
const GOODS = [
  [/food|baker|cake|restaurant|kitchen|caf[eé]|coffee|catering|deli/i,
    '<path d="M4 34h52v4H4z" fill="#fff8ec"/><path d="M9 34c0-12 18-12 18 0z" fill="#e0a45c"/><path d="M33 34v-9h16v9z" fill="#f6b8c4"/><path d="M33 25c3-6 13-6 16 0z" fill="#fff"/><circle cx="41" cy="18" r="2.4" fill="#d93a26"/>'],
  [/\b(vet|pet|animal|groom)/i,
    '<g fill="#fff"><ellipse cx="17" cy="20" rx="4.5" ry="6"/><ellipse cx="26" cy="12" rx="4.5" ry="6.5"/><ellipse cx="37" cy="12" rx="4.5" ry="6.5"/><ellipse cx="46" cy="20" rx="4.5" ry="6"/><path d="M31 20c8 0 14 9 12 14-2 6-8 2-12 2s-10 4-12-2c-2-5 4-14 12-14z"/></g>'],
  [/yoga|\bgym|fitness|dance|training/i,
    '<path d="M10 34c10-8 14-8 21-8s11 0 21 8c-8 5-14 1-21 1s-13 4-21-1z" fill="#ffd98a"/><path d="M24 28c0-10 14-10 14 0z" fill="#ffd98a"/><circle cx="31" cy="12" r="5.5" fill="#ffd98a"/>'],
  [/optic|glasses|eye/i,
    '<g fill="#dff1f8" stroke="#fff" stroke-width="2.5"><circle cx="18" cy="24" r="11"/><circle cx="44" cy="24" r="11"/><path d="M29 22q2-3 4 0" fill="none"/></g>'],
  [/carpet|\brugs?\b|floor|\btile/i,
    '<g stroke-width="2"><path d="M8 38V10h11v28z" fill="#d93a26"/><path d="M8 16h11M8 32h11" stroke="#ffd98a"/><path d="M24 38V5h11v33z" fill="#6fbf8b"/><path d="M24 11h11M24 32h11" stroke="#fff"/><path d="M40 38V14h11v24z" fill="#a9c7e8"/><path d="M40 20h11M40 32h11" stroke="#30477f"/></g>'],
  [/dent|health|clinic|doctor|spa|chiro|ortho/i,
    '<path d="M14 12c5-4 8 0 11 0s7-4 11 0c5 5 0 13-2 24-1 4-5 3-5-1 0-6-7-6-7 0 0 4-4 5-5 1-3-11-8-19-3-24z" fill="#fff"/>'],
  [/flor|flower|garden|plant/i,
    '<path d="M12 38l3-13h12l3 13zM36 38l2-9h10l2 9z" fill="#d98b6a"/><path d="M21 25V14M43 29V19" stroke="#6fbf8b" stroke-width="2.5"/><g fill="#f6b8c4"><circle cx="17" cy="12" r="5"/><circle cx="25" cy="12" r="5"/><circle cx="21" cy="6" r="5"/></g><circle cx="21" cy="11" r="3" fill="#ffd98a"/><circle cx="43" cy="16" r="6" fill="#ffd98a"/>'],
  [/book|print|paper|sign/i,
    '<path d="M4 36h52v3H4z" fill="#fff8ec"/><path d="M9 36V14h7v22z" fill="#d93a26"/><path d="M17 36V18h6v18z" fill="#ffd98a"/><path d="M24 36V11h8v25z" fill="#6fbf8b"/><path d="M35 36l6-21 7 2-6 21z" fill="#a9c7e8"/>'],
  [/tailor|cloth|bridal|dress|fabric|uphol|curtain/i,
    '<path d="M22 10l8 5 8-5 12 7-5 9-5-3v15H20V23l-5 3-5-9z" fill="#fff8ec"/><path d="M30 15v23" stroke="#c9b48c" stroke-width="1.5"/>'],
  [/jewel|watch/i,
    '<path d="M18 16h24l7 8-19 15L11 24z" fill="#bfeaf5"/><path d="M11 24h38M24 16l-3 8 9 15 9-15-3-8" fill="none" stroke="#fff" stroke-width="1.5"/>'],
  [/\b(auto|cars?\b|garage|tires?\b|body shop)/i,
    '<path d="M4 33v-8l8-2 6-9h20l8 9 8 2v8z" fill="#d93a26"/><path d="M19 16h8v7H15zM30 16h7l5 7H30z" fill="#dff1f8"/><circle cx="16" cy="33" r="5" fill="#1b2436"/><circle cx="43" cy="33" r="5" fill="#1b2436"/>'],
  [/./,
    '<path d="M4 36h52v3H4z" fill="#fff8ec"/><path d="M9 36V22h15v14z" fill="#d98b6a"/><path d="M27 36V13h12v23z" fill="#a9c7e8"/><path d="M42 36V26h11v10z" fill="#ffd98a"/><path d="M30 18h6M12 27h9" stroke="#fff" stroke-width="2"/>'],
];

const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
export { esc };

function hash(name) {
  let h = 7;
  for (const c of name) h = (h * 31 + c.codePointAt(0)) >>> 0;
  // Stir the bits, or names of a similar length would all get the same roof.
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return (h ^ (h >>> 15)) >>> 0;
}

// Split a name over at most two lines and shrink it until it fits the sign.
function signLines(name) {
  const words = name.split(/\s+/);
  let lines = [name];
  if (name.length > 13 && words.length > 1) {
    let best = Infinity;
    for (let i = 1; i < words.length; i++) {
      const pair = [words.slice(0, i).join(' '), words.slice(i).join(' ')];
      const longest = Math.max(pair[0].length, pair[1].length);
      if (longest < best) { best = longest; lines = pair; }
    }
  }
  lines = lines.map(l => l.length > 24 ? l.slice(0, 23).trimEnd() + '…' : l);
  const longest = Math.max(...lines.map(l => l.length));
  return { lines, size: Math.min(lines.length > 1 ? 15 : 19, 148 / (longest * 0.56)) };
}

function roof(kind, top, trim, wall) {
  switch (kind) {
    case 0: return `<path d="M-4 ${top - 10}h184v12H-4z" fill="${trim}"/>`;
    case 1: return `<path d="M0 ${top}v-8h30v-12h28v-10h60v10h28v12h30v8z" fill="${wall}"/><path d="M-2 ${top - 3}h180v6H-2z" fill="${trim}"/>`;
    case 2: return `<path d="M-6 ${top + 2}L88 ${top - 38}l94 40z" fill="${trim}"/><circle cx="88" cy="${top - 14}" r="7" class="glass"/>`;
    case 3: return `<path d="M28 ${top}a60 34 0 0 1 120 0z" fill="${wall}"/><path d="M-4 ${top - 4}h184v8H-4z" fill="${trim}"/><circle cx="88" cy="${top - 15}" r="8" fill="${trim}"/>`;
    default: return `<path d="M112 ${top - 8}v-14M136 ${top - 8}v-14" stroke="#5b4636" stroke-width="3"/><path d="M108 ${top - 22}h32v-18h-32z" fill="#a87955"/><path d="M105 ${top - 39}l19-10 19 10z" fill="#7d5539"/><path d="M-4 ${top - 9}h184v11H-4z" fill="${trim}"/>`;
  }
}

function upperWindows(kind, top, wear, h) {
  let out = '';
  let n = 0;
  for (let y = top + 16; y + 30 <= 146; y += 44) {
    for (const x of kind === 2 ? [22, 98] : [19, 71, 123]) {
      const w = kind === 2 ? 56 : 34;
      const id = n++;
      if (wear >= 4 && id === h % 3) { // boarded up
        out += `<path d="M${x} ${y}h${w}v30h-${w}z" fill="#8d7355"/><path d="M${x} ${y + 9}h${w}M${x} ${y + 20}h${w}" stroke="#6b553d" stroke-width="1.5"/>`;
        continue;
      }
      const lit = wear < 4 && (h >> id) % 3 !== 0 ? ' lit' : '';
      out += kind === 1
        ? `<path d="M${x} ${y + 30}V${y + 13}a17 15 0 0 1 34 0v17z" class="glass${lit}"/>`
        : `<path d="M${x} ${y}h${w}v30h-${w}z" class="glass${lit}"/>`;
      out += `<path d="M${x + 3} ${y + 29}L${x + w - 8} ${y + 4}h5L${x + 14} ${y + 29}z" fill="#fff" opacity=".14"/>`;
      if (kind === 3) out += `<path d="M${x - 7} ${y}h6v30h-6zM${x + w + 1} ${y}h6v30h-6z" fill="#14213d" opacity=".28"/>`;
      out += `<path d="M${x - 3} ${y + 30}h${w + 6}v4h-${w + 6}z" fill="#fff" opacity=".65"/>`;
    }
  }
  return out;
}

function awning(kind, trim, wear) {
  if (kind === 1) {
    const torn = wear >= 4 ? 'l-20 0-6-9-9 9-12-5-8 5' : '';
    return `<path d="M10 192h156l10 22${torn}H0z" fill="${trim}"/><path d="M0 214h${wear >= 4 ? 118 : 176}v5H0z" fill="#fff" opacity=".5"/>`;
  }
  let out = '';
  for (let i = 0; i < 8; i++) {
    const torn = (wear >= 4 && i === 5) || (wear >= 5 && i === 1);
    out += `<path d="M${i * 22} 192h22v${torn ? '12l-7-5-7 7-8-4' : '17a11 8 0 0 1-22 0'}z" fill="${i % 2 ? '#fff8ec' : trim}"/>`;
  }
  return out;
}

export function shop(b) {
  const h = hash(b.name);
  const known = b.state === 'checked' || b.verdict === 'dated';
  const wear = b.outdated;
  const fade = c => `color-mix(in srgb, ${c}, #b3aa9b ${known ? wear * 9 : 0}%)`;
  const [wall, trim] = PAINTS[h % PAINTS.length].map(fade);
  const top = 152 - b.established * 24;
  const roofKind = (h >> 4) % 5;
  const flip = (h >> 7) % 2;
  const windowX = flip ? 72 : 12, doorX = flip ? 18 : 114;
  const { lines, size } = signLines(b.name);
  const goods = GOODS.find(([test]) => test.test(b.trade || ' '))[1];
  const waiting = b.state === 'waiting';
  const sign = lines.map((line, i) => `<text x="88" y="${lines.length > 1 ? 168 + i * 15 : 177}" text-anchor="middle" font-family="Gabarito, system-ui, sans-serif" font-weight="600" font-size="${size.toFixed(1)}" fill="${wear >= 4 ? '#cbc7bc' : '#fff'}">${esc(line)}</text>`).join('');

  return `<svg viewBox="-6 ${top - 52} 188 ${FLOOR - top + 52}" aria-hidden="true">
<path d="M0 ${top}h176v${FLOOR - top}H0z" fill="${wall}"/><path d="M158 ${top}h18v${FLOOR - top}h-18z" fill="#14213d" opacity=".09"/>
${roof(roofKind, top, trim, wall)}${upperWindows((h >> 10) % 4, top, wear, h >> 13)}
<g${wear >= 5 ? ' transform="rotate(-2.4 88 172)"' : ''}><rect x="8" y="152" width="160" height="38" rx="3" fill="#14213d"/>${sign}</g>
<path d="M${windowX} 216h92v60h-92z" class="glass lit"/>
${waiting ? '' : `<g transform="translate(${windowX + 16} 236)" opacity="${1 - wear * 0.12}">${goods}</g>`}
<path d="M${windowX} 276L${windowX + 58} 216h18L${windowX + 24} 276z" fill="#fff" opacity=".13"/>
${wear >= 5 ? `<path d="M${windowX + 60} 216l-6 17 9 8-12 14 5 21M${windowX + 63} 241l22 9M${windowX + 51} 255l-21 5" fill="none" stroke="#fff" stroke-width="1.3" opacity=".75"/>` : ''}
<path d="M${windowX - 4} 276h100v7H${windowX - 4}z" fill="#fff" opacity=".7"/>
<path d="M${doorX} 220h44v80h-44z" fill="#ffe7a3"/><path d="M${doorX} 300h44l-11-16h-22z" fill="#f2c65a"/>
<g class="leaf"><path d="M${doorX} 220h44v80h-44z" fill="#d93a26"/><path d="M${doorX + 7} 228h30v32H${doorX + 7}z" class="glass"/><circle cx="${doorX + 37}" cy="270" r="2.7" fill="#fff"/>
${b.visits.length ? `<path d="M${doorX + 11} 264h20v14h-20z" fill="#fff"/><path d="M${doorX + 16} 271l4 4 7-8" fill="none" stroke="#1d7a4c" stroke-width="2.4"/>` : ''}</g>
${b.state === 'failed' && !b.verdict ? `<path d="M${windowX} 216h92v60h-92z" fill="#9aa3b2"/><path d="M${windowX} 224h92m-92 9h92m-92 9h92m-92 9h92m-92 9h92m-92 9h92" stroke="#7d8798" stroke-width="2"/>` : ''}
${awning((h >> 16) % 2, trim, wear)}
${wear >= 4 ? `<path d="M22 300l5-9-6-8 7-7M160 ${top + 8}l-7 14 6 9-8 15" fill="none" stroke="#14213d" stroke-width="1.6" opacity=".45"/><path d="M${doorX + 46} 300q-1-9-6-12m6 12q0-11 4-15m-4 15q3-7 8-8" fill="none" stroke="#5d7f4f" stroke-width="2"/>` : ''}
${known && wear <= 1 ? `<path d="M${flip ? 162 : 2} 300l-2-14h14l-2 14z" fill="#a8583a"/><g fill="#4f9a68"><circle cx="${flip ? 163 : 3}" cy="282" r="6"/><circle cx="${flip ? 171 : 11}" cy="282" r="6"/><circle cx="${flip ? 167 : 7}" cy="275" r="6"/></g>` : ''}
${waiting ? `<path d="M4 ${top - 8}V300M172 ${top - 8}V300M4 ${top + 20}h168M4 210h168M4 ${top + 20}L172 210" fill="none" stroke="#e0a030" stroke-width="4" opacity=".9"/>` : ''}
</svg>`;
}

// A little street furniture between some of the shops.
export function furniture(i) {
  const lamp = '<path d="M20 300V176" stroke="var(--post)" stroke-width="4"/><path d="M12 300h16v-6H12z" fill="var(--post)"/><circle cx="20" cy="168" r="11" class="lamp"/>';
  const tree = '<path d="M20 300v-52" stroke="#7d5539" stroke-width="6"/><circle cx="20" cy="222" r="22" fill="#5fa878"/><circle cx="8" cy="236" r="14" fill="#4f9a68"/><circle cx="33" cy="237" r="13" fill="#6cb886"/>';
  return i % 3 === 1 ? `<svg class="prop" viewBox="-8 140 56 160" aria-hidden="true">${lamp}</svg>`
    : i % 3 === 2 ? `<svg class="prop" viewBox="-8 140 56 160" aria-hidden="true">${tree}</svg>` : '';
}
