// 렌더 · 배치 측정 · 스트레스 검사 (한 번의 브라우저 실행으로 여러 작업)
//   node pw.js jobs.json
// jobs.json: [{"cmd":"render","html":"a.html","out":"dir/a"},          -> dir/a_p1.png, dir/a_p2.png …
//             {"cmd":"measure","html":"a.html","out":"a.measure.json"},  -> 점유 격자(48x68), 값 칸 수
//             {"cmd":"stress","html":"a.html","out":"a.stress.json","shot":"dir/a_stress"}]
// 외부 요청(글꼴 등)은 막는다. 쪽은 .page 요소, 없으면 body.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const GW = 48, GH = 68;            // 점유 격자 크기 (설계서 2절)
const FILL = '가나다라마바사아자차카타파하0123456789';

async function open(browser, html) {
  const page = await browser.newPage({ viewport: { width: 1200, height: 1000 }, deviceScaleFactor: 2 });
  await page.route('**/*', r => (r.request().url().startsWith('file:') ? r.continue() : r.abort()));
  await page.goto('file://' + path.resolve(html), { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  return page;
}

async function render(browser, job) {
  const page = await open(browser, job.html);
  fs.mkdirSync(path.dirname(job.out), { recursive: true });
  let els = await page.$$('.page');
  if (!els.length) els = [await page.$('body')];
  const files = [];
  for (let i = 0; i < els.length; i++) {
    const f = `${job.out}_p${i + 1}.png`;
    await els[i].screenshot({ path: f });
    files.push(f);
  }
  await page.close();
  return { pages: files.length, files };
}

// 브라우저 안에서: 글자 사각형, 테두리 선, svg 도형을 모아 문서 기준 격자로 찍는다.
const MEASURE = ({ GW, GH }) => {
  const pages = [...document.querySelectorAll('.page')];
  const roots = pages.length ? pages : [document.body];
  const rs = roots.map(e => e.getBoundingClientRect());
  const doc = { x: Math.min(...rs.map(r => r.left)), y: Math.min(...rs.map(r => r.top)),
                r: Math.max(...rs.map(r => r.right)), b: Math.max(...rs.map(r => r.bottom)) };
  const W = doc.r - doc.x, H = doc.b - doc.y;
  const grid = new Array(GW * GH).fill(0);
  const mark = (l, t, r, b) => {
    const x0 = Math.max(0, Math.floor((l - doc.x) / W * GW)), x1 = Math.min(GW - 1, Math.floor((r - doc.x - 0.01) / W * GW));
    const y0 = Math.max(0, Math.floor((t - doc.y) / H * GH)), y1 = Math.min(GH - 1, Math.floor((b - doc.y - 0.01) / H * GH));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) grid[y * GW + x] = 1;
  };
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    if (!n.textContent.trim()) continue;
    const rg = document.createRange(); rg.selectNodeContents(n);
    for (const r of rg.getClientRects()) if (r.width > 0 && r.height > 0) mark(r.left, r.top, r.right, r.bottom);
  }
  for (const el of document.body.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (el instanceof SVGElement && el.tagName.toLowerCase() !== 'svg') { mark(r.left, r.top, r.right, r.bottom); continue; }
    const side = (w, s) => parseFloat(w) > 0 && s !== 'none' && s !== 'hidden';
    if (side(cs.borderTopWidth, cs.borderTopStyle)) mark(r.left, r.top, r.right, r.top + 1);
    if (side(cs.borderBottomWidth, cs.borderBottomStyle)) mark(r.left, r.bottom - 1, r.right, r.bottom);
    if (side(cs.borderLeftWidth, cs.borderLeftStyle)) mark(r.left, r.top, r.left + 1, r.bottom);
    if (side(cs.borderRightWidth, cs.borderRightStyle)) mark(r.right - 1, r.top, r.right, r.bottom);
  }
  return { grid, w: W, h: H, pages: roots.length, fields: document.querySelectorAll('[data-field]').length };
};

// 브라우저 안에서: 값 칸을 길게 바꾼 뒤 쪽 넘침·잘림·겹침을 잰다.
const STRESS = ({ FILL }) => {
  const fields = [...document.querySelectorAll('[data-field]')];
  for (const el of fields) {
    const t = el.textContent || '';
    const len = Math.max(24, 3 * t.length);
    let s = ''; for (let i = 0; s.length < len; i++) s += FILL[i % FILL.length];
    el.textContent = s;
  }
  const textRects = [];      // [rect, ownerField]
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    if (!n.textContent.trim()) continue;
    const owner = n.parentElement.closest('[data-field]');
    const rg = document.createRange(); rg.selectNodeContents(n);
    for (const r of rg.getClientRects()) if (r.width > 0 && r.height > 0) textRects.push([r, owner]);
  }
  const area = r => Math.max(0, r.right - r.left) * Math.max(0, r.bottom - r.top);
  const inter = (a, b) => area({ left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom) });
  const out = [];
  for (const el of fields) {
    const why = [];
    const mine = textRects.filter(([, o]) => o === el).map(([r]) => r);
    const pg = el.closest('.page') || document.body;
    const pr = pg.getBoundingClientRect();
    for (const r of mine) if (r.right > pr.right + 1 || r.bottom > pr.bottom + 1 || r.left < pr.left - 1) { why.push('page'); break; }
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') {
        const ar = a.getBoundingClientRect();
        if (mine.some(r => r.right > ar.right + 1 || r.bottom > ar.bottom + 1 || r.left < ar.left - 1 || r.top < ar.top - 1)) { why.push('clip'); break; }
      }
    }
    outer: for (const r of mine) for (const [o, owner] of textRects) {
      if (owner === el) continue;
      const i = inter(r, o);
      if (i > 0.15 * Math.min(area(r), area(o))) { why.push('overlap'); break outer; }
    }
    out.push({ key: el.getAttribute('data-field'), broken: why.length > 0, why });
  }
  return out;
};

// ---- 2차 (설계서 9절) ----
// 워터마크 판정: 자신·조상의 불투명도 곱 < 0.6 이거나 회전된 조상이 있음
const HELPERS = `
  window.__faint = (el) => {
    let op = 1;
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
      const cs = getComputedStyle(a);
      op *= parseFloat(cs.opacity || '1');
      const t = cs.transform;
      if (t && t !== 'none') { const m = t.match(/matrix\\(([^)]+)\\)/); if (m) { const v = m[1].split(',').map(Number); if (Math.abs(v[1]) > 0.05) return true; } }
    }
    return op < 0.6;
  };`;

const STRESS2 = ({ FILL, stressEmpty = false }) => {
  eval(window.__helpers);
  const fields = [...document.querySelectorAll('[data-field]')];
  const isMark = el => /^[\s✓✔■☑▣√vV]*$/.test(el.textContent || '') ;
  const marks = new Set(fields.filter(el => {
    if (!stressEmpty || el.textContent.trim()) return isMark(el);
    return el.matches('[type="checkbox"], [type="radio"], [role="checkbox"], [role="radio"]') ||
      /(?:^|[._-])(?:check|checkbox|radio|option|seal|stamp|signature)(?:[._-]|$)/i.test(el.dataset.field);
  }));
  for (const el of fields) {
    if (marks.has(el)) continue;
    const t = el.textContent || '';
    const len = Math.max(24, 3 * t.length);
    let s = ''; for (let i = 0; s.length < len; i++) s += FILL[i % FILL.length];
    el.textContent = s;
  }
  const textRects = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    if (!n.textContent.trim()) continue;
    if (window.__faint(n.parentElement)) continue;          // 워터마크 제외
    const owner = n.parentElement.closest('[data-field]');
    const rg = document.createRange(); rg.selectNodeContents(n);
    for (const r of rg.getClientRects()) if (r.width > 0 && r.height > 0) textRects.push([r, owner]);
  }
  const area = r => Math.max(0, r.right - r.left) * Math.max(0, r.bottom - r.top);
  const inter = (a, b) => area({ left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom) });
  const out = [];
  for (const el of fields) {
    if (marks.has(el)) continue;                              // 체크 기호만 있는 칸 제외
    const why = [];
    const mine = textRects.filter(([, o]) => o === el).map(([r]) => r);
    const pg = el.closest('.page') || document.body;
    const pr = pg.getBoundingClientRect();
    const paperBottom = pr.top + pr.width * 1.414 * 1.03;
    for (const r of mine) if (r.right > pr.right + 1 || r.bottom > pr.bottom + 1 || r.left < pr.left - 1) { why.push('page'); break; }
    for (const r of mine) if (r.bottom > paperBottom) { why.push('paper'); break; }
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') {
        const ar = a.getBoundingClientRect();
        if (mine.some(r => r.right > ar.right + 1 || r.bottom > ar.bottom + 1 || r.left < ar.left - 1 || r.top < ar.top - 1)) { why.push('clip'); break; }
      }
    }
    outer: for (const r of mine) for (const [o, owner] of textRects) {
      if (owner === el || (owner && marks.has(owner))) continue;
      const i = inter(r, o);
      if (i > 0.15 * Math.min(area(r), area(o))) { why.push('overlap'); break outer; }
    }
    out.push({ key: el.getAttribute('data-field'), broken: why.length > 0, why });
  }
  const pages = [...document.querySelectorAll('.page')];
  const ratios = (pages.length ? pages : [document.body]).map(p => { const r = p.getBoundingClientRect(); return r.height / r.width; });
  return { fields: out, page_ratios: ratios };
};

// 값 칸 밖 인쇄 글자 덩어리들의 이웃 관계 (바로 오른쪽 R, 바로 아래 B)
const MEASURE2 = () => {
  eval(window.__helpers);
  const blocks = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    const t = n.textContent.replace(/\s+/g, '');
    if (!t) continue;
    const p = n.parentElement;
    if (p.closest('[data-field]') || p.closest('style,script') || window.__faint(p)) continue;
    const rg = document.createRange(); rg.selectNodeContents(n);
    const rs = [...rg.getClientRects()].filter(r => r.width > 0 && r.height > 0);
    if (!rs.length) continue;
    blocks.push({ t, l: Math.min(...rs.map(r => r.left)), r: Math.max(...rs.map(r => r.right)), top: Math.min(...rs.map(r => r.top)), b: Math.max(...rs.map(r => r.bottom)) });
  }
  const rel = [];
  for (const a of blocks) {
    let right = null, rd = 1e9, below = null, bd = 1e9;
    for (const b of blocks) {
      if (b === a) continue;
      const vo = Math.min(a.b, b.b) - Math.max(a.top, b.top);
      if (vo > 0.5 * Math.min(a.b - a.top, b.b - b.top) && b.l >= a.r - 2 && b.l - a.r < rd) { rd = b.l - a.r; right = b; }
      const ho = Math.min(a.r, b.r) - Math.max(a.l, b.l);
      if (ho > 0 && b.top >= a.b - 2 && b.top - a.b < bd) { bd = b.top - a.b; below = b; }
    }
    if (right) rel.push(a.t + '␟R␟' + right.t);
    if (below) rel.push(a.t + '␟B␟' + below.t);
  }
  return { blocks: blocks.length, relations: rel };
};

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  let done = 0, failed = 0;
  for (const job of jobs) {
    try {
      let res;
      if (job.cmd === 'render') res = await render(browser, job);
      else {
        const page = await open(browser, job.html);
        await page.evaluate(h => { window.__helpers = h; }, HELPERS);
        if (job.cmd === 'measure') res = await page.evaluate(MEASURE, { GW, GH });
        else if (job.cmd === 'measure2') res = await page.evaluate(MEASURE2);
        else if (job.cmd === 'stress2') { res = await page.evaluate(STRESS2, { FILL }); if (job.shot) { fs.mkdirSync(path.dirname(job.shot), { recursive: true }); await page.screenshot({ path: job.shot + '.png', fullPage: true }); } }
        else if (job.cmd === 'stress') {
          res = { fields: await page.evaluate(STRESS, { FILL }) };
          if (job.shot) { fs.mkdirSync(path.dirname(job.shot), { recursive: true }); await page.screenshot({ path: job.shot + '.png', fullPage: true }); }
        }
        await page.close();
        fs.mkdirSync(path.dirname(job.out), { recursive: true });
        fs.writeFileSync(job.out, JSON.stringify(res));
      }
      done++;
    } catch (e) {
      failed++;
      console.error(`FAIL ${job.cmd} ${job.html}: ${e.message.split('\n')[0]}`);
    }
  }
  await browser.close();
  console.log(`jobs ${jobs.length}, ok ${done}, failed ${failed}`);
})();
