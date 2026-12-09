// ---------- The money series v2 (Dec 9 2026, Miami night look): 4 versions in one composition (engine/moneyx.py) ----------
//   stack     $10,000 (or $100,000) in a stock, stacked in $100 bills on a Miami beach; a person stands there from the first frame
//   famous    famous money (deals, jackpots, market values) stacked in $100 bills against the world
//   product   the thing bought at launch vs the same money in the maker's stock: a grid of the product fills up as the stock grows
//   duel      $10,000 in A vs $10,000 in B: two stacks on the same floor, heights exactly proportional at every moment
// v2 fixes: one continuous camera (the scale is a smooth function of the stack, things fade in and out, nothing pops or switches);
// the amounts always on screen (the strip under the headline: what went in, and the live number); every label has its own slot.
// Narrated (engine/racevoice.py) with subtitles. Timeline: hook (headline + question) -> growth -> the ending -> the logo outro.
// Everything sits between y 600 and 1440 centered on the full width; subtitles at 1500.
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, Masthead, PAL, clamp01, lerp, outBack, smooth, useEdFonts} from './kit';
import {Cap, Glass, MONT, MiamiBg, NEO, NeoHead, Pill, useNeoFonts} from './neo';

type Thing = [string, string, number, string];    // key, name, height in cm, emoji
export type EdMoneyProps = {kind: 'stack' | 'famous' | 'product' | 'duel';
  pill: string; head: [string, string]; ask: string; verdict: string; source: string; hook: number; grow: number; outroAt: number; duration: number;
  music?: string | null; voice?: string | null; subs?: {a: number; b: number; text: string}[];
  strip?: {left: string; right: string};            // the amounts strip: what went in (left) and the live number's label (right)
  scene?: 'beach' | 'world'; things?: Thing[]; from?: number; to?: number; start?: number; value?: number; label?: string;
  product?: {name: string; price: number; year: number; icon: string; company: string}; mult?: number;
  a?: {label: string; v: number[]}; b?: {label: string; v: number[]}; years?: [number, number]};

const GY = 1300;                                   // the ground line
const TOP = 720;                                   // the scene's top (the amounts strip sits above it)
const money = (v: number) => v >= 1e12 ? `$${(v / 1e12).toFixed(1)}T` : v >= 1e9 ? `$${(v / 1e9).toFixed(1)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(2)}M`
  : `$${Math.round(v).toLocaleString('en-US')}`;
const length = (cm: number) => cm >= 1e6 ? `${Math.round(cm / 1e5).toLocaleString('en-US')} km` : cm >= 1e5 ? `${(cm / 1e5).toFixed(1)} km`
  : cm >= 100 ? `${(cm / 100).toFixed(1)} m` : cm >= 10 ? `${Math.round(cm)} cm` : `${cm.toFixed(1)} cm`;
const logLerp = (a: number, b: number, u: number) => Math.exp(lerp(Math.log(Math.max(a, 1e-9)), Math.log(Math.max(b, 1e-9)), u));
const EM: React.CSSProperties = {fontFamily: '"Apple Color Emoji","Noto Color Emoji",sans-serif', lineHeight: 1};

// the label over a stack: a big number and a small line
const Tag: React.FC<{x: number; y: number; big: string; small: string; gold?: boolean}> = ({x, y, big, small, gold}) => (
  <div style={{position: 'absolute', left: x, top: y, transform: 'translate(-50%, -100%)', textAlign: 'center', whiteSpace: 'nowrap', zIndex: 6}}>
    <div style={{fontFamily: 'Anton', fontSize: 54, lineHeight: 1, color: gold ? NEO.gold : '#fff', textShadow: '0 3px 0 #12021f, 0 0 18px rgba(0,0,0,.7)'}}>{big}</div>
    {small && <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 18, letterSpacing: 2, color: '#e6d8ff', textShadow: '0 2px 6px rgba(0,0,0,.9)'}}>{small}</div>}
  </div>
);

// a stack of $100 bills, front + side + top, straps
const Bills: React.FC<{x: number; w: number; h: number; glow?: string; dim?: boolean}> = ({x, w, h, glow, dim}) => {
  const d = 26;
  return (
    <div style={{position: 'absolute', left: x, top: GY - h, width: w + d, height: h + d, filter: dim ? 'grayscale(.7) brightness(.7)' : undefined}}>
      <div style={{position: 'absolute', left: 10, right: -20, top: h - 6, height: 26, borderRadius: '50%', background: 'rgba(0,0,0,.45)', filter: 'blur(6px)'}} />
      <div style={{position: 'absolute', left: w, top: -d * 0.55, width: d, height: h, background: '#3f7a46', transform: 'skewY(-28.8deg)', transformOrigin: '0 100%'}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: w, height: h,
        background: 'repeating-linear-gradient(0deg, rgba(0,40,10,.22) 0 1px, transparent 1px 6px), repeating-linear-gradient(0deg, transparent 0 39px, #f3e6c2 39px 53px), linear-gradient(90deg, #9fd99a, #5f9e62)',
        boxShadow: glow ? `0 0 26px ${glow}` : undefined, outline: glow ? `3px solid ${glow}` : undefined}} />
      <div style={{position: 'absolute', left: 0, top: -d * 0.55, width: w, height: d * 0.55, background: '#c9f0c2', transform: 'skewX(-61deg)', transformOrigin: '0 100%'}} />
    </div>
  );
};

const Ground: React.FC = () => (
  <div style={{position: 'absolute', left: 110, width: 860, top: GY, height: 12, borderRadius: 6, background: `linear-gradient(90deg, ${NEO.cyan}, ${NEO.pink})`,
    boxShadow: `0 0 22px ${NEO.pink}`, zIndex: 5}} />
);

// the amounts strip: what went in, and the live number
const Strip: React.FC<{left: string; label: string; value: string; gold: boolean}> = ({left, label, value, gold}) => (
  <Glass radius={22} style={{position: 'absolute', left: 120, width: 840, top: 600, height: 88, display: 'flex', alignItems: 'center', padding: '0 26px', gap: 16, boxSizing: 'border-box'}}>
    <div style={{flex: 1, fontFamily: MONT, fontWeight: 900, fontSize: 24, letterSpacing: 1, color: '#e6d8ff', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{left}</div>
    <div style={{textAlign: 'right', whiteSpace: 'nowrap'}}>
      <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 15, letterSpacing: 2, color: 'rgba(255,255,255,.6)'}}>{label}</div>
      <div style={{fontFamily: 'Anton', fontSize: 44, lineHeight: 1, color: gold ? NEO.gold : NEO.pink,
        textShadow: gold ? '0 0 20px rgba(255,211,106,.6)' : '0 0 20px rgba(255,79,168,.5)'}}>{value}</div>
    </div>
  </Glass>
);

// stack (beach) and famous (world). One continuous camera: px per cm is a smooth function of the stack's height, never a jump.
// Every thing keeps its own slot (4 slots, things in size order) and fades in when it's big enough to see, out when too tall to fit.
const SLOTS = [500, 625, 750, 875];
const Tower: React.FC<{p: EdMoneyProps; u: number; end: boolean}> = ({p, u, end}) => {
  const things = p.things ?? [], to = p.to ?? 100, m = logLerp(p.from ?? 1, to, u);
  const sc = 520 / Math.max(m * 1.2, 200);         // at the start the view fits a person: the stack starts tiny next to them
  const sh = Math.max(3, m * sc);
  const vis = (hpx: number) => smooth(22, 40, hpx) * (1 - smooth(540, 580, hpx));
  return (
    <>
      <div style={{position: 'absolute', left: 0, right: 0, top: TOP, height: GY - TOP + 6, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: 0, top: -TOP, width: 1080, height: 1920}}>
          {things.map((x, i) => {
            const hpx = x[2] * sc, o = vis(hpx), cx = SLOTS[i % 4], done = x[2] <= m;
            if (o <= 0.01) return null;
            return (
              <div key={x[0]} style={{opacity: o}}>
                <div style={{position: 'absolute', left: cx - 42, top: GY - hpx, width: 84, height: hpx, borderRadius: '14px 14px 0 0',
                  background: done ? 'linear-gradient(rgba(255,79,168,.45), rgba(255,79,168,.12))' : 'linear-gradient(rgba(255,255,255,.28), rgba(255,255,255,.06))',
                  border: `2px solid ${done ? NEO.pink : 'rgba(255,255,255,.6)'}`, borderBottom: 'none', boxShadow: done ? `0 0 18px ${NEO.pink}` : undefined}} />
                <div style={{...EM, position: 'absolute', left: cx, top: GY - hpx - 60, fontSize: 50, transform: 'translateX(-50%)', filter: 'drop-shadow(0 4px 8px rgba(0,0,0,.6))'}}>{x[3]}</div>
              </div>
            );
          })}
          <Bills x={190} w={160} h={sh} glow={end ? NEO.gold : undefined} />
        </div>
      </div>
      {things.map((x, i) => {
        const o = vis(x[2] * sc), done = x[2] <= m;
        if (o <= 0.01) return null;
        return (
          <div key={x[0]} style={{position: 'absolute', left: SLOTS[i % 4], top: GY + 22, transform: 'translateX(-50%)', textAlign: 'center', width: 124, opacity: o}}>
            <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 15, letterSpacing: 1, lineHeight: 1.15, color: done ? NEO.pink : '#fff', textShadow: '0 2px 6px #000'}}>
              {done ? '✓ ' : ''}{x[1].toUpperCase()}</div>
            <div style={{fontFamily: MONT, fontWeight: 800, fontSize: 15, color: '#d9c8ff', textShadow: '0 2px 6px #000'}}>{length(x[2])}</div>
          </div>
        );
      })}
      <Ground />
      <Tag x={283} y={Math.max(TOP + 90, GY - sh - 34)} big={length(m)} small="IN $100 BILLS" gold={end} />
    </>
  );
};

// product: the thing at its launch price (left card), the stock money now (right card), and a grid of the thing lighting up:
// how many of it the stock money buys today (3 rows of 10 at most). Fixed slots, nothing overlaps.
const Product: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const pr = p.product!, mult = p.mult ?? 1, cur = Math.pow(mult, u);
  const per = mult > 30 ? Math.ceil(mult / 30) : 1, n = Math.ceil(mult / per), lit = cur / per;
  const card = outBack(clamp01((t - 0.4) / 0.45), 1.6), cols = 10, cell = 84;
  const inRow = (r: number) => Math.min(cols, n - r * cols);
  const name = pr.name.toUpperCase();
  return (
    <>
      <Glass radius={26} style={{position: 'absolute', left: 120, width: 400, top: TOP + 10, height: 250, transform: `scale(${card})`, transformOrigin: '50% 50%',
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6}}>
        <div style={{...EM, fontSize: 80}}>{pr.icon}</div>
        <div style={{fontFamily: 'Anton', fontSize: name.length > 16 ? 28 : 36, lineHeight: 1.05, color: '#fff', textAlign: 'center', padding: '0 14px'}}>{name}</div>
        <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 20, letterSpacing: 1, color: '#e6d8ff'}}>{money(pr.price)} · {pr.year}</div>
      </Glass>
      <Glass radius={26} style={{position: 'absolute', left: 560, width: 400, top: TOP + 10, height: 250, opacity: smooth(p.hook - 0.3, p.hook, t),
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 4, outline: end ? `3px solid ${NEO.gold}` : undefined}}>
        <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 18, letterSpacing: 2, color: 'rgba(255,255,255,.7)'}}>IN {pr.company.toUpperCase()} STOCK</div>
        <div style={{fontFamily: 'Anton', fontSize: 72, lineHeight: 1, color: end ? NEO.gold : '#fff', textShadow: '0 3px 0 #12021f'}}>{money(pr.price * cur)}</div>
        <div style={{fontFamily: 'Anton', fontSize: 40, color: NEO.pink, textShadow: '0 0 18px rgba(255,79,168,.6)'}}>{cur >= 10 ? Math.round(cur) : cur.toFixed(1)}x</div>
      </Glass>
      <div style={{position: 'absolute', left: 120, width: 840, top: TOP + 286, textAlign: 'center', fontFamily: MONT, fontWeight: 900, fontSize: 20, letterSpacing: 2,
        color: '#e6d8ff', opacity: smooth(p.hook - 0.3, p.hook, t), whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>
        {per > 1 ? `HOW MANY IT BUYS NOW · 1 ICON = ${per}` : 'HOW MANY IT BUYS NOW'}</div>
      {Array.from({length: n}, (_, k) => {
        const on = clamp01(lit - k), r = Math.floor(k / cols), c = k % cols;
        const x0 = 540 - (inRow(r) * cell) / 2;
        return <div key={k} style={{...EM, position: 'absolute', left: x0 + c * cell, top: TOP + 326 + r * cell, width: cell, height: cell, fontSize: 54,
          display: 'grid', placeItems: 'center', opacity: (0.18 + 0.82 * on) * smooth(p.hook - 0.3, p.hook, t), transform: `scale(${0.72 + 0.28 * outBack(on, 2)})`,
          filter: on >= 1 ? 'none' : 'grayscale(1)'}}>{pr.icon}</div>;
      })}
    </>
  );
};

// duel: both stacks on the same floor; the leader is always full height, the other exactly in proportion
const Duel: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const A = p.a!, B = p.b!, n = Math.min(A.v.length, B.v.length), f = u * (n - 1);
  const at = (v: number[]) => { const i = Math.floor(f), j = Math.min(n - 1, i + 1); return lerp(v[i], v[j], f - i); };
  const va = at(A.v), vb = at(B.v), top = Math.max(va, vb), H = 470;
  const lead = va >= vb ? 0 : 1, C0 = p.hook - 1.8;
  const count = t < C0 ? null : t < C0 + 0.6 ? 3 : t < C0 + 1.2 ? 2 : t < p.hook ? 1 : null;
  return (
    <>
      <Ground />
      {[[A, va, 210], [B, vb, 620]].map(([s, v, x]: any, i) => {
        const h = Math.max(4, (v / top) * H), w = i === lead && t >= p.hook;
        return (
          <React.Fragment key={i}>
            <Bills x={x} w={210} h={h} glow={w ? (end ? NEO.gold : NEO.pink) : undefined} dim={end && !w} />
            <Tag x={x + 105} y={GY - h - 34} big={money(v)} small={w ? 'IN THE LEAD 👑' : ''} gold={end && w} />
            <div style={{position: 'absolute', left: x + 105, top: GY + 24, transform: 'translateX(-50%)', fontFamily: MONT, fontWeight: 900, fontSize: 24, letterSpacing: 2,
              color: '#fff', textShadow: '0 2px 6px #000', whiteSpace: 'nowrap'}}>{s.label.toUpperCase()}</div>
          </React.Fragment>
        );
      })}
      {count && <div style={{position: 'absolute', left: 0, width: 1080, top: 820, textAlign: 'center', fontFamily: 'Anton', fontSize: 220, color: '#fff', zIndex: 8,
        textShadow: '0 8px 0 #4a0832, 0 0 50px rgba(255,79,168,.85)', transform: `scale(${0.6 + 0.4 * outBack(clamp01(((t - C0) % 0.6) / 0.25), 2)})`}}>{count}</div>}
    </>
  );
};

export const EdMoney: React.FC<EdMoneyProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useEdFonts();
  useNeoFonts();
  const g = clamp01((t - p.hook) / p.grow);
  const u = g < 0.5 ? 2 * g * g : 1 - Math.pow(-2 * g + 2, 2) / 2;
  const end = t >= p.hook + p.grow;
  const beach = p.kind === 'stack';
  const fade = 1 - smooth(p.outroAt - 0.2, p.outroAt, t);
  const yrs = p.years ?? [2015, 2026];
  const live = p.kind === 'stack' ? money(logLerp(p.start ?? 1, p.value ?? 1, u))
    : p.kind === 'famous' ? money(p.value ?? 0)
    : p.kind === 'product' ? money((p.product?.price ?? 0) * Math.pow(p.mult ?? 1, u))
    : String(Math.round(lerp(yrs[0], yrs[1], u)));
  return (
    <AbsoluteFill style={{background: NEO.deep}}>
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.voice ? 0.32 : 0.3} loop />}
      <Sequence from={Math.round(p.hook * fps)} durationInFrames={30}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.6} /></Sequence>
      <Sequence from={Math.round((p.hook + p.grow) * fps)} durationInFrames={30}><Audio src={staticFile('sfx/impact.mp3')} volume={0.8} /></Sequence>
      {beach ? <AbsoluteFill><Img src={staticFile('neo/miami.jpg')} style={{width: 1080, height: 1920}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: GY + 6, bottom: 0, background: 'linear-gradient(#e7c58f, #c89c62 40%, #7a5a3a)'}} /></AbsoluteFill>
        : <MiamiBg t={t} dof={1} dur={p.duration} />}
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 600, background: 'linear-gradient(rgba(8,2,22,.88) 45%, transparent)'}} />
      <Masthead P={PAL.night} label="" top={160} />
      <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center'}}><Pill>{p.pill}</Pill></div>
      <div style={{position: 'absolute', left: 50, right: 50, top: 322, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: smooth(0, 0.3, t)}}>
        <NeoHead parts={[p.head[0] + '\n', p.head[1], '']} size={Math.max(p.head[0].length, p.head[1].length) > 26 ? 66 : 78} style={{whiteSpace: 'pre-line'}} />
      </div>
      {(p.subs ?? []).filter((s) => t >= s.a && t < s.b).map((s) => (
        <div key={s.a} style={{position: 'absolute', left: 120, width: 840, top: 1500, zIndex: 30}}><Cap text={s.text} size={44} /></div>))}
      <AbsoluteFill style={{opacity: fade}}>
        {p.strip && <Strip left={p.strip.left} label={p.strip.right} value={live} gold={end} />}
        {p.kind === 'product' ? <Product p={p} u={u} t={t} end={end} /> : p.kind === 'duel' ? <Duel p={p} u={u} t={t} end={end} /> : <Tower p={p} u={u} end={end} />}
        <div style={{position: 'absolute', left: 0, width: 1080, top: 1372, zIndex: 9, opacity: smooth(0.4, 0.7, t) * (1 - smooth(p.hook - 0.3, p.hook, t))}}>
          <Cap text={p.ask} size={38} /></div>
        {end && <div style={{position: 'absolute', left: 0, width: 1080, top: 1372, zIndex: 9, transform: `scale(${outBack(clamp01((t - p.hook - p.grow - 0.2) / 0.35), 1.8)})`}}>
          <Cap text={p.verdict} hot size={40} /></div>}
        <div style={{position: 'absolute', left: 84, right: 84, top: 1452, textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 17, color: 'rgba(255,255,255,.55)'}}>{p.source}</div>
      </AbsoluteFill>
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
