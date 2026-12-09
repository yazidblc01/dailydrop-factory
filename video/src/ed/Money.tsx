// ---------- The money series (Dec 2026 Miami night look): 7 versions in one composition (engine/moneyx.py) ----------
//   stack     a stack of $100 bills grows on a Miami beach past real things (scene "beach"); famous: the same against the world
//   product   the thing bought at launch, next to the stack the same money in the maker's stock is worth now
//   duel      two stacks race year by year; pick one before it starts
//   weight    the money on a balance against things that weigh the same
//   vault     the money as 1 kg gold bars piling up in a vault
//   distance  the money in $1 bills end to end along a glowing route, passing real distances
// Timeline: the hook (headline + question) for `hook` s, the growth for `grow` s, then the verdict, then the logo outro.
// Everything sits between y 600 and 1440 and left of x 912 (the apps' buttons).
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, Masthead, PAL, clamp01, lerp, outBack, outCubic, smooth, useEdFonts} from './kit';
import {Cap, Glass, MONT, MiamiBg, NEO, NeoHead, Pill, useNeoFonts} from './neo';

type Thing = [string, string, number, string];    // key, name, size (cm, kg or km), emoji
export type EdMoneyProps = {kind: 'stack' | 'famous' | 'product' | 'duel' | 'weight' | 'vault' | 'distance';
  pill: string; head: [string, string]; ask: string; verdict: string; source: string; hook: number; grow: number; outroAt: number; duration: number;
  music?: string | null; scene?: 'beach' | 'world'; things?: Thing[]; from?: number; to?: number; start?: number; value?: number; label?: string;
  product?: {name: string; price: number; year: number; icon: string; company: string}; mult?: number;
  a?: {label: string; v: number[]}; b?: {label: string; v: number[]}; years?: [number, number]};

const GY = 1300;                                   // the ground line
const money = (v: number) => v >= 1e12 ? `$${(v / 1e12).toFixed(1)}T` : v >= 1e9 ? `$${(v / 1e9).toFixed(1)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(1)}M`
  : `$${Math.round(v).toLocaleString('en-US')}`;
const length = (cm: number) => cm >= 1e6 ? `${Math.round(cm / 1e5).toLocaleString('en-US')} km` : cm >= 1e5 ? `${(cm / 1e5).toFixed(1)} km`
  : cm >= 100 ? `${(cm / 100).toFixed(1)} m` : `${Math.round(cm)} cm`;
const mass = (kg: number) => kg >= 1000 ? `${(kg / 1000).toFixed(1)} t` : kg >= 10 ? `${Math.round(kg)} kg` : `${kg.toFixed(1)} kg`;
const dist = (k: number) => k >= 10 ? `${Math.round(k).toLocaleString('en-US')} km` : `${k.toFixed(1)} km`;
const logLerp = (a: number, b: number, u: number) => Math.exp(lerp(Math.log(Math.max(a, 1e-9)), Math.log(Math.max(b, 1e-9)), u));
const EM: React.CSSProperties = {fontFamily: '"Apple Color Emoji","Noto Color Emoji",sans-serif', lineHeight: 1};

// the label over a stack or a thing: a big number and a small line
const Tag: React.FC<{x: number; y: number; big: string; small: string; gold?: boolean; k?: number}> = ({x, y, big, small, gold, k = 1}) => (
  <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%, -100%) scale(${k})`, transformOrigin: '50% 100%', textAlign: 'center', whiteSpace: 'nowrap'}}>
    <div style={{fontFamily: 'Anton', fontSize: 54, lineHeight: 1, color: gold ? NEO.gold : '#fff', textShadow: '0 3px 0 #12021f, 0 0 18px rgba(0,0,0,.7)'}}>{big}</div>
    <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 18, letterSpacing: 2, color: '#e6d8ff', textShadow: '0 2px 6px rgba(0,0,0,.9)'}}>{small}</div>
  </div>
);

// a stack of $100 bills, front + side + top, straps every 46 px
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

const Ground: React.FC<{y?: number}> = ({y = GY}) => (
  <div style={{position: 'absolute', left: 50, width: 860, top: y, height: 12, borderRadius: 6, background: `linear-gradient(90deg, ${NEO.cyan}, ${NEO.pink})`, boxShadow: `0 0 22px ${NEO.pink}`}} />
);

// stack (beach) and famous (world): the stack grows on a log scale; the view zooms out so it always fits
const Tower: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const things = p.things ?? [], from = p.from ?? 1, to = p.to ?? 100;
  const m = logLerp(from, to, u);
  const next = things.find((x) => x[2] > m);
  // the view fits the stack and, when it's at most 3x taller, the next thing to pass (so nothing is ever drawn bigger than the screen)
  const fitNext = next && next[2] <= m * 3 ? next[2] * 1.04 : 0;
  const H = 600, sc = H / Math.max(m * 1.18, fitNext, 20);
  const passed = things.filter((x) => x[2] <= m);
  const show = [...passed.slice(-2), ...(next && fitNext ? [next] : [])];
  const v = p.start ? (p.value ?? 0) * (m / to) : (p.value ?? 0) * (m / to);
  const sh = Math.max(4, m * sc);
  return (
    <>
      <div style={{position: 'absolute', left: 0, right: 0, top: 600, height: GY - 600 + 6, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: 0, top: -600, width: 1080, height: 1920}}>
          {show.map((x, i) => {
            // each thing is a glass pillar exactly its real height on this scale, its icon on top (emoji proportions can't be trusted)
            const hpx = x[2] * sc, done = x[2] <= m, cx = 560 + i * 150;
            return (
              <React.Fragment key={x[0]}>
                <div style={{position: 'absolute', left: cx - 45, top: GY - hpx, width: 90, height: hpx, borderRadius: '14px 14px 0 0',
                  background: done ? 'linear-gradient(rgba(255,79,168,.45), rgba(255,79,168,.12))' : 'linear-gradient(rgba(255,255,255,.28), rgba(255,255,255,.06))',
                  border: `2px solid ${done ? NEO.pink : 'rgba(255,255,255,.6)'}`, borderBottom: 'none', boxShadow: done ? `0 0 18px ${NEO.pink}` : undefined}} />
                <div style={{...EM, position: 'absolute', left: cx, top: Math.max(612, GY - hpx - 70), fontSize: 60, transform: 'translateX(-50%)',
                  filter: 'drop-shadow(0 4px 8px rgba(0,0,0,.6))'}}>{x[3]}</div>
              </React.Fragment>
            );
          })}
          <Bills x={150} w={150} h={sh} glow={end ? NEO.gold : undefined} />
        </div>
      </div>
      {show.map((x, i) => (
        <div key={x[0]} style={{position: 'absolute', left: 560 + i * 150, top: GY + 22, transform: 'translateX(-50%)', textAlign: 'center', width: 160}}>
          <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 16, letterSpacing: 1, color: x[2] <= m ? NEO.pink : '#fff', textShadow: '0 2px 6px #000'}}>
            {x[2] <= m ? '✓ ' : ''}{x[1].toUpperCase()}</div>
          <div style={{fontFamily: MONT, fontWeight: 800, fontSize: 15, color: '#d9c8ff', textShadow: '0 2px 6px #000'}}>{length(x[2])}</div>
        </div>
      ))}
      <Ground />
      <Tag x={238} y={Math.max(700, GY - sh - 30)} big={length(m)} small={p.start ? `${money(v)} IN $100 BILLS` : (p.label ?? '')} gold={end} k={end ? 1 + 0.04 * Math.sin(t * 6) : 1} />
    </>
  );
};

const Product: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const pr = p.product!, mult = p.mult ?? 1;
  const cur = Math.pow(mult, u), v = pr.price * cur;
  const h = 40 + 170 * Math.log10(Math.max(1, cur)), card = outBack(clamp01((t - 0.5) / 0.45), 1.6);
  return (
    <>
      <Ground />
      <div style={{position: 'absolute', left: 110, top: GY - 320, width: 240, height: 310, transform: `scale(${card})`, transformOrigin: '50% 100%'}}>
        <Glass radius={26} style={{width: 240, height: 310}}>
          <div style={{position: 'absolute', inset: 14, borderRadius: 18, background: 'linear-gradient(160deg,#ff9a5a,#ff4fa8 55%,#5b2a8c)', display: 'grid', placeItems: 'center'}}>
            <div style={{textAlign: 'center'}}>
              <div style={{...EM, fontSize: 110}}>{pr.icon}</div>
              <div style={{fontFamily: 'Anton', fontSize: pr.name.length > 14 ? 30 : 40, lineHeight: 1.05, padding: '6px 10px', textShadow: '0 3px 0 #12021f'}}>{pr.name.toUpperCase()}</div>
            </div>
          </div>
        </Glass>
      </div>
      <Tag x={230} y={GY + 84} big={money(pr.price)} small={`${pr.name.toUpperCase()}, ${pr.year}`} />
      <div style={{position: 'absolute', left: 405, top: GY - 230, fontFamily: 'Anton', fontSize: 86, color: NEO.pink, textShadow: '0 0 26px rgba(255,79,168,.7)'}}>VS</div>
      {t >= p.hook && <Bills x={590} w={190} h={h} glow={end ? NEO.gold : undefined} />}
      {t >= p.hook && <Tag x={700} y={GY - h - 36} big={money(v)} small={`${money(pr.price)} OF ${pr.company.toUpperCase()} STOCK`} gold={end} />}
    </>
  );
};

const Duel: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const A = p.a!, B = p.b!, n = Math.min(A.v.length, B.v.length), f = u * (n - 1);
  const at = (v: number[]) => { const i = Math.floor(f), j = Math.min(n - 1, i + 1); return lerp(v[i], v[j], f - i); };
  const va = at(A.v), vb = at(B.v);
  const all = [...A.v.slice(0, n), ...B.v.slice(0, n)], lo = Math.log(Math.min(...all, 10000) * 0.8), hi = Math.log(Math.max(...all));
  const hOf = (v: number) => 40 + ((Math.log(v) - lo) / Math.max(1e-6, hi - lo)) * 560;
  const yrs = p.years ?? [2015, 2026], year = Math.round(lerp(yrs[0], yrs[1], u));
  const lead = va >= vb ? 0 : 1;
  const count = t < 0.9 ? null : t < 1.5 ? 3 : t < 2.1 ? 2 : t < p.hook ? 1 : null;
  return (
    <>
      <Ground />
      {[[A, va, 180], [B, vb, 600]].map(([s, v, x]: any, i) => {
        const h = hOf(v), w = i === lead && t >= p.hook;
        return (
          <React.Fragment key={i}>
            <Bills x={x} w={200} h={h} glow={w ? (end ? NEO.gold : NEO.pink) : undefined} dim={end && !w} />
            <Tag x={x + 100} y={GY - h - 36} big={money(v)} small={`${s.label.toUpperCase()}${w ? ' 👑' : ''}`} gold={end && w} />
            <div style={{position: 'absolute', left: x + 100, top: GY + 24, transform: 'translateX(-50%)', fontFamily: MONT, fontWeight: 900, fontSize: 22, letterSpacing: 2,
              color: '#fff', textShadow: '0 2px 6px #000', whiteSpace: 'nowrap'}}>{s.label.toUpperCase()}</div>
          </React.Fragment>
        );
      })}
      <div style={{position: 'absolute', right: 120, top: 610, fontFamily: 'Anton', fontSize: 64, color: 'transparent', WebkitTextStroke: `3px ${end ? NEO.gold : NEO.cyan}`,
        textShadow: '0 0 26px rgba(79,224,255,.6)', opacity: smooth(p.hook - 0.3, p.hook, t)}}>{year}</div>
      {count && <div style={{position: 'absolute', left: 0, width: 960, top: 820, textAlign: 'center', fontFamily: 'Anton', fontSize: 220, color: '#fff',
        textShadow: '0 8px 0 #4a0832, 0 0 50px rgba(255,79,168,.85)', transform: `scale(${0.6 + 0.4 * outBack(clamp01(((t - 0.9) % 0.6) / 0.25), 2)})`}}>{count}</div>}
    </>
  );
};

const Weight: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const things = p.things ?? [], kg = logLerp(p.from ?? 0.1, p.to ?? 10, u);
  const obj = things.reduce((a, x) => (Math.abs(Math.log(kg / x[2])) < Math.abs(Math.log(kg / a[2])) ? x : a), things[0]);   // the closest weight
  const tilt = Math.max(-9, Math.min(9, -Math.log(kg / obj[2]) * 14));
  const cx = 480, cy = 1010, arm = 330, rows = Math.min(5, 1 + Math.floor(u * 5));
  const ly = cy - Math.sin((tilt * Math.PI) / 180) * arm, ry = cy + Math.sin((tilt * Math.PI) / 180) * arm;
  const bricks: React.ReactNode[] = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < 5 - r; c++)
    bricks.push(<div key={`${r}-${c}`} style={{position: 'absolute', left: cx - arm - 100 + c * 40 + r * 20, top: ly + 46 - (r + 1) * 26, width: 38, height: 24, borderRadius: 3,
      background: 'repeating-linear-gradient(0deg, rgba(0,40,10,.25) 0 1px, transparent 1px 5px), linear-gradient(90deg,#9fd99a,#5f9e62)', border: '1px solid #3f7a46'}} />);
  return (
    <>
      <div style={{position: 'absolute', left: cx - 14, top: cy, width: 28, height: GY - cy, background: 'linear-gradient(90deg,#9aa,#fff,#889)', borderRadius: 6}} />
      <div style={{position: 'absolute', left: cx - 100, top: GY - 16, width: 200, height: 26, borderRadius: 13, background: '#c9cfe0'}} />
      <div style={{position: 'absolute', left: cx - arm - 30, top: cy - 9, width: 2 * arm + 60, height: 18, borderRadius: 9, background: 'linear-gradient(#fff,#9aa)',
        transform: `rotate(${tilt}deg)`, boxShadow: '0 0 18px rgba(255,255,255,.4)'}} />
      {[[cx - arm, ly, NEO.gold], [cx + arm, ry, '#c9cfe0']].map(([x, y, c]: any, i) => (
        <React.Fragment key={i}>
          <div style={{position: 'absolute', left: x - 2, top: y, width: 4, height: 46, background: '#ddd'}} />
          <div style={{position: 'absolute', left: x - 110, top: y + 46, width: 220, height: 14, borderRadius: 7, background: c, boxShadow: `0 0 16px ${c}`}} />
        </React.Fragment>
      ))}
      {bricks}
      <div style={{...EM, position: 'absolute', left: cx + arm, top: ry + 46, fontSize: 150, transform: 'translate(-50%,-100%)'}}>{obj[3]}</div>
      <Tag x={cx - arm} y={ly + 150} big={mass(kg)} small={`${money((p.value ?? 0) * kg / (p.to ?? 1))} IN $100s`} gold={end} />
      <Tag x={cx + arm} y={ry + 150} big={mass(obj[2])} small={obj[1].toUpperCase()} />
    </>
  );
};

const Vault: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const to = p.to ?? 1, cur = logLerp(p.from ?? 0.1, to, u), per = to > 60 ? Math.ceil(to / 60) : 1;
  const filled = Math.min(60, Math.floor(cur / per)), frac = cur / per - Math.floor(cur / per);
  const rows = [12, 11, 10, 9, 8, 7, 3];
  const bars: React.ReactNode[] = [];
  let k = 0;
  rows.forEach((n, r) => { for (let c = 0; c < n; c++, k++) {
    const on = k < filled ? 1 : k === filled ? frac : 0;
    if (on <= 0) continue;
    const x = 480 - (n * 64) / 2 + c * 64, y = 1230 - r * 34;
    bars.push(<div key={k} style={{position: 'absolute', left: x, top: y, width: 60, height: 30, opacity: on, clipPath: 'polygon(10% 0, 90% 0, 100% 100%, 0 100%)',
      background: 'linear-gradient(#fff3b0, #e0a92a 70%, #b8860b)', boxShadow: '0 0 10px rgba(255,211,106,.5)'}} />);
  } });
  return (
    <>
      <div style={{position: 'absolute', left: 60, top: 620, width: 840, height: 660, borderRadius: 30, background: 'radial-gradient(ellipse at 50% 30%, #3a2a10, #120a04 70%)',
        border: '6px solid #6b5a3a', boxShadow: 'inset 0 0 80px #000, 0 30px 80px rgba(0,0,0,.7)'}} />
      <div style={{position: 'absolute', left: 700, top: 650, width: 170, height: 170, borderRadius: '50%', border: '16px solid #8a7a5a', background: 'radial-gradient(#5a4a2a,#2a1e0a)',
        transform: `rotate(${t * 20}deg)`}} />
      <div style={{position: 'absolute', left: 0, width: 960, top: 1240, height: 70, background: 'radial-gradient(ellipse, rgba(255,211,106,.35), transparent 70%)'}} />
      {bars}
      <Tag x={420} y={790} big={cur >= 2 ? `${Math.round(cur).toLocaleString('en-US')} BARS` : `${cur.toFixed(1)} BARS`} small={per > 1 ? `1 BAR ON SCREEN = ${per} KG` : (p.label ?? '')} gold={end} />
    </>
  );
};

const Distance: React.FC<{p: EdMoneyProps; u: number; t: number; end: boolean}> = ({p, u, t, end}) => {
  const things = p.things ?? [], d = logLerp(p.from ?? 0.1, p.to ?? 10, u);
  const passed = things.filter((x) => x[2] <= d), next = things.find((x) => x[2] > d);
  const list = [...passed.slice(-3), ...(next ? [next] : [])];
  const path = 'M70,520 C210,480 230,340 370,320 S570,260 630,170 S770,90 810,50';
  return (
    <>
      <Glass style={{position: 'absolute', left: 60, top: 620, width: 840, height: 440, overflow: 'hidden'}}>
        <svg width={840} height={440} viewBox="0 0 840 560" preserveAspectRatio="none" style={{position: 'absolute', inset: 0}}>
          <defs><linearGradient id="rd" x1="0" x2="1"><stop offset="0" stopColor={NEO.gold} /><stop offset="1" stopColor={NEO.pink} /></linearGradient></defs>
          {Array.from({length: 18}, (_, i) => <line key={`v${i}`} x1={i * 50} x2={i * 50} y1={0} y2={560} stroke="rgba(170,130,255,.08)" />)}
          {Array.from({length: 14}, (_, i) => <line key={`h${i}`} y1={i * 42} y2={i * 42} x1={0} x2={840} stroke="rgba(170,130,255,.08)" />)}
          <path d={path} fill="none" stroke="rgba(255,255,255,.14)" strokeWidth={14} strokeLinecap="round" />
          <path d={path} fill="none" stroke="url(#rd)" strokeWidth={14} strokeLinecap="round" pathLength={1} strokeDasharray={`${Math.max(0.001, u)} 1`}
            style={{filter: `drop-shadow(0 0 10px ${NEO.pink})`}} />
          <circle cx={70} cy={520} r={14} fill={NEO.cyan} />
        </svg>
      </Glass>
      <Tag x={480} y={880} big={dist(d)} small={`${Math.round((p.value ?? 0) * d / (p.to ?? 1)).toLocaleString('en-US')} $1 BILLS`} gold={end} />
      {list.map((x, i) => {
        const done = x[2] <= d;
        return (
          <div key={x[0]} style={{position: 'absolute', left: 84, width: 820, top: 1080 + i * 58, height: 50, borderRadius: 14, display: 'flex', alignItems: 'center',
            gap: 14, padding: '0 18px', background: done ? 'rgba(255,79,168,.16)' : 'rgba(20,6,40,.85)', border: `1.5px solid ${done ? 'rgba(255,79,168,.6)' : 'rgba(255,255,255,.13)'}`}}>
            <span style={{...EM, fontSize: 28}}>{x[3]}</span>
            <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 22, flex: 1, color: '#fff'}}>{x[1]}</span>
            <span style={{fontFamily: 'Anton', fontSize: 26, color: done ? NEO.pink : 'rgba(255,255,255,.6)'}}>{done ? '✓ ' : ''}{dist(x[2])}</span>
          </div>
        );
      })}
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
  const Body = {stack: Tower, famous: Tower, product: Product, duel: Duel, weight: Weight, vault: Vault, distance: Distance}[p.kind];
  const fade = 1 - smooth(p.outroAt - 0.2, p.outroAt, t);
  return (
    <AbsoluteFill style={{background: NEO.deep}}>
      {p.music && <Audio src={staticFile(p.music)} volume={0.3} loop />}
      <Sequence from={Math.round(p.hook * fps)} durationInFrames={30}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.6} /></Sequence>
      <Sequence from={Math.round((p.hook + p.grow) * fps)} durationInFrames={30}><Audio src={staticFile('sfx/impact.mp3')} volume={0.8} /></Sequence>
      {beach ? <AbsoluteFill><Img src={staticFile('neo/miami.jpg')} style={{width: 1080, height: 1920}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: GY + 6, bottom: 0, background: 'linear-gradient(#e7c58f, #c89c62 40%, #7a5a3a)'}} /></AbsoluteFill>
        : <MiamiBg t={t} dof={1} dur={p.duration} />}
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 600, background: 'linear-gradient(rgba(8,2,22,.88) 45%, transparent)'}} />
      <Masthead P={PAL.night} label="" top={160} />
      <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center'}}><Pill>{p.pill}</Pill></div>
      <div style={{position: 'absolute', left: 50, right: 50, top: 322, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: smooth(0, 0.3, t)}}>
        <NeoHead parts={[p.head[0] + '\n', p.head[1], '']} size={Math.max(p.head[0].length, p.head[1].length) > 26 ? 70 : 80} style={{whiteSpace: 'pre-line'}} />
      </div>
      <AbsoluteFill style={{opacity: fade}}>
        <Body p={p} u={u} t={t} end={end} />
        <div style={{position: 'absolute', left: 0, width: 960, top: 1372, opacity: smooth(0.4, 0.7, t) * (1 - smooth(p.hook + 0.6, p.hook + 1.0, t))}}>
          <Cap text={p.ask} size={38} /></div>
        {end && <div style={{position: 'absolute', left: 0, width: 960, top: 1372, transform: `scale(${outBack(clamp01((t - p.hook - p.grow - 0.2) / 0.35), 1.8)})`}}>
          <Cap text={p.verdict} hot size={40} /></div>}
        <div style={{position: 'absolute', left: 84, right: 84, top: 1452, textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 17, color: 'rgba(255,255,255,.55)'}}>{p.source}</div>
      </AbsoluteFill>
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
