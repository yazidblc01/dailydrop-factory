// ---------- Stock race v3: the trading cards race (Dec 2026 Miami night look, design E) ----------
// $1,000 in each of 4 stocks, one glass card each: logo, name, rank, value, % change and its own chart drawing in live.
// The cards stay sorted by rank (#1 top left): on an overtake two cards slide and swap places, with a pop.
// guess (cards at $1,000, 3 2 1) -> race -> the hold (FINAL, the winner's card in gold with its multiple, the worst greys out)
// -> results (a glass winner card, the others ranked) -> outro. Same props as EdRace (stockrace.py), so the data side doesn't change.
import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, Masthead, PAL, clamp01, lerp, outBack, outCubic, smooth, useEdFonts} from './kit';
import {Cap, Glass, MONT, MiamiBg, NEO, NeoHead, Pill, useNeoFonts} from './neo';
import type {EdRaceProps} from './Race';

type Line = EdRaceProps['lines'][number];
const money = (v: number) => v < 10000 ? `$${Math.round(v).toLocaleString('en-US')}` : v < 1e6 ? `$${Math.round(v / 1000)}K` : `$${(v / 1e6).toFixed(1)}M`;
const DARKS = ['#FFFFFF', '#000000', '#0A0A0A', '#1A1A1A', '#111111', '#222222'];
const colOf = (l: Line) => { const c = (DARKS.includes(l.color.toUpperCase()) ? l.fg : l.color).toUpperCase(); return DARKS.includes(c) ? '#E9E3FF' : c; };
const mult = (v: number) => v / 1000 >= 10 ? `${Math.round(v / 1000)}x` : `${(v / 1000).toFixed(1)}x`;
const UP = '#3dff9a', DOWN = '#ff4f6a', GOLD = NEO.gold;
// a readable version of a brand colour on the night sky: dark blues and greys get lifted toward white
const lift = (c: string) => {
  const h = c.replace('#', ''), n = parseInt(h.length === 3 ? h.split('').map((x) => x + x).join('') : h, 16);
  const r = n >> 16 & 255, g = n >> 8 & 255, b = n & 255, lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  if (lum > 0.5) return c;
  const m = (x: number) => Math.round(x + (255 - x) * 0.5);
  return `rgb(${m(r)},${m(g)},${m(b)})`;
};

// the 2x2 grid, centered (Dec 9 2026: centered on the full width, the apps overlays no longer matter)
const CW = 410, CH = 340;
const SLOTS = [[120, 640], [550, 640], [120, 1000], [550, 1000]];
const SWAP = 0.4, COOL = 0.7;          // a swap slides for 0.4 s; at most one change of order every 0.7 s, so cards never jitter

const Logo: React.FC<{l: Line; size: number}> = ({l, size}) => (
  <div style={{width: size, height: size, borderRadius: '50%', background: '#fff', border: `${Math.round(size / 12)}px solid ${colOf(l)}`, boxSizing: 'border-box',
    display: 'grid', placeItems: 'center', overflow: 'hidden', flex: 'none'}}>
    {l.logo ? <Img src={staticFile(l.logo)} style={{width: size * 0.6, height: size * 0.6, objectFit: 'contain'}} />
      : <div style={{fontFamily: MONT, fontWeight: 900, fontSize: size * 0.42, color: '#14051f'}}>{l.name[0]}</div>}
  </div>
);

export const EdCards: React.FC<EdRaceProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useEdFonts();
  useNeoFonts();
  const G = p.guess, R = p.race, H = p.hold ?? 2.4, E = G + R + H;
  const N = p.years.length, n = Math.min(4, p.lines.length);
  const lines = p.lines.slice(0, n);
  const ease = (x: number) => { const k = clamp01(x); return k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; };
  const kAt = (tt: number) => 0.15 * clamp01((tt - G) / R) + 0.85 * ease((tt - G) / R);
  const at = (l: Line, f: number) => { const ff = Math.max(0, Math.min(N - 1, f)); const i = Math.floor(ff), j = Math.min(N - 1, i + 1); return lerp(l.values[i], l.values[j], ff - i); };
  const rankOf = (vals: number[]) => [...vals.keys()].sort((a, b) => vals[b] - vals[a]);

  // the order of the cards over time: [frame it starts, the order], a new order at most every COOL seconds
  const orders = useMemo(() => {
    const out: [number, number[]][] = [[0, [...Array(n).keys()]]];
    for (let fr = Math.round(G * fps); fr <= Math.round((G + R) * fps) + 1; fr++) {
      const ff = kAt(fr / fps) * (N - 1);
      const o = rankOf(lines.map((l) => at(l, ff)));
      const last = out[out.length - 1];
      if (o.join() !== last[1].join() && fr - last[0] >= COOL * fps) out.push([fr, o]);
    }
    return out;
  }, []);
  const k = orders.filter(([fr]) => fr <= frame).length - 1;
  const [since, ord] = orders[k], prevOrd = k > 0 ? orders[k - 1][1] : ord;
  const sk = outCubic(clamp01((frame - since) / (SWAP * fps)));
  const slotOf = (i: number) => {          // where card i is now: sliding from its old slot to its new one
    const a = SLOTS[prevOrd.indexOf(i)], b = SLOTS[ord.indexOf(i)];
    return [lerp(a[0], b[0], sk), lerp(a[1], b[1], sk)];
  };
  const swaps = orders.slice(1).map(([fr]) => fr);
  const lead = ord[0];

  const f = t < G ? 0 : kAt(t) * (N - 1);
  const vals = lines.map((l) => at(l, f));
  const label = p.months ? p.months[Math.min(p.months.length - 1, Math.round(f))] : String(Math.round(lerp(p.years[0], p.years[N - 1], f / (N - 1))));
  const fin = t >= G + R;
  const hk = outBack(clamp01((t - G - R) / 0.3), 2.2);
  const worst = rankOf(vals)[n - 1];
  const order = [...lines].sort((a, b) => b.final - a.final);
  const phaseA = 1 - smooth(G - 0.25, G + 0.05, t);
  const raceK = 1 - smooth(E + 0.1, E + 0.45, t);
  const resK = smooth(E + 0.15, E + 0.4, t) * (1 - smooth(p.outroAt - 0.2, p.outroAt, t));
  const C0 = G - 2.4;                    // the countdown ends with the guess phase (the narrator can make it longer)
  const count = t < C0 ? null : t < C0 + 0.8 ? 3 : t < C0 + 1.6 ? 2 : t < G ? 1 : null;
  const cPop = outBack(clamp01(((t - C0) % 0.8) / 0.25), 2.2);
  const what = (p.what ?? '').toUpperCase();
  const yEnd = p.months ? p.months[p.months.length - 1] : String(Math.round(p.years[N - 1]));
  const headK = (a: number, b: number) => smooth(a, a + 0.3, t) * (b < 0 ? 1 : 1 - smooth(b - 0.2, b, t));
  const pop = swaps.filter((s) => s <= frame).pop();
  const popK = pop !== undefined ? Math.max(0, 1 - (frame - pop) / (fps * 0.45)) : 0;

  const card = (l: Line, i: number) => {
    const [x, y] = slotOf(i), v = vals[i], c = lift(colOf(l)), up = v >= 1000, pct = Math.round((v / 1000 - 1) * 100);
    const isLead = i === lead && t >= G, win = fin && i === lead, low = fin && i === worst;
    const tone = up ? UP : DOWN;
    // the chart: the full period across, drawn up to now; the scale grows with what's been seen, $1,000 always in view
    const fi = Math.floor(f);
    const seen = l.values.slice(0, fi + 1).concat([v]);
    const lo = Math.min(1000, ...seen) * 0.92, hi = Math.max(1000 * 1.15, ...seen) * 1.04;
    const W = CW - 40, cy0 = CH - 26, ch = 118;
    const px = (j: number) => 20 + (W * j) / (N - 1), py = (q: number) => cy0 - ((q - lo) / (hi - lo)) * ch;
    const pts = seen.map((q, j) => [j < seen.length - 1 ? px(j) : px(f), py(q)]);
    const line = pts.map((q) => q.join(',')).join(' ');
    const area = `M${px(0)},${cy0} L` + pts.map((q) => q.join(',')).join(' L') + ` L${px(f)},${cy0}Z`;
    const sc = 1 + (isLead ? 0.035 : 0) + (isLead ? 0.05 * popK : 0);
    const moving = sk < 1 && prevOrd.indexOf(i) !== ord.indexOf(i);
    return (
      <div key={l.name} style={{position: 'absolute', left: x, top: y, width: CW, height: CH, transform: `scale(${sc})`, zIndex: moving ? 5 : isLead ? 4 : 1,
        filter: low ? 'grayscale(.9) brightness(.65)' : undefined}}>
        <Glass radius={28} style={{width: CW, height: CH, background: 'linear-gradient(180deg,#24093f,#10041f)', boxShadow: win ? `0 0 ${50 + 20 * Math.abs(Math.sin(t * 5))}px ${GOLD}, 0 30px 80px rgba(0,0,0,.6)`
          : isLead ? `0 0 50px ${c}, 0 30px 80px rgba(0,0,0,.6)` : undefined, outline: win ? `3px solid ${GOLD}` : undefined, outlineOffset: -2}}>
          <svg width={CW} height={CH} style={{position: 'absolute', inset: 0}}>
            <defs><linearGradient id={`ar${i}`} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor={tone} stopOpacity={0.4} /><stop offset="1" stopColor={tone} stopOpacity={0} /></linearGradient></defs>
            <line x1={20} x2={CW - 20} y1={py(1000)} y2={py(1000)} stroke="rgba(255,255,255,.22)" strokeWidth={2} strokeDasharray="6 7" />
            {t >= G && <><path d={area} fill={`url(#ar${i})`} />
              <polyline points={line} fill="none" stroke={tone} strokeWidth={5} strokeLinejoin="round" strokeLinecap="round" style={{filter: `drop-shadow(0 0 6px ${tone})`}} />
              <circle cx={px(f)} cy={py(v)} r={7} fill="#fff" stroke={tone} strokeWidth={4} /></>}
          </svg>
          <div style={{position: 'absolute', left: 22, top: 20, right: 70, display: 'flex', alignItems: 'center', gap: 14}}>
            <Logo l={l} size={58} />
            <div style={{fontFamily: MONT, fontWeight: 900, fontSize: l.name.length > 10 ? 24 : 30, color: '#fff', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{l.name}</div>
          </div>
          <div style={{position: 'absolute', right: 22, top: 20, fontFamily: 'Anton', fontSize: 38, color: isLead ? GOLD : 'rgba(255,255,255,.35)'}}>#{ord.indexOf(i) + 1}</div>
          <div style={{position: 'absolute', left: 24, top: 94, fontFamily: 'Anton', fontSize: 66, lineHeight: 1, color: win ? GOLD : '#fff', textShadow: '0 4px 0 #12021f'}}>{money(t < G ? 1000 : v)}</div>
          <div style={{position: 'absolute', left: 26, top: 166, fontFamily: MONT, fontWeight: 900, fontSize: 24, color: t < G ? 'rgba(255,255,255,.5)' : tone}}>
            {t < G ? '0%' : `${up ? '▲ +' : '▼ '}${pct}%`}</div>
        </Glass>
        {isLead && !fin && <div style={{position: 'absolute', right: -8, top: -24, transform: `scale(${1 + 0.25 * popK})`, fontFamily: MONT, fontWeight: 900, fontSize: 22, color: '#14051f',
          background: GOLD, padding: '5px 14px', borderRadius: 10, boxShadow: '0 0 22px rgba(255,211,106,.8)', whiteSpace: 'nowrap'}}>👑 LEADING</div>}
        {win && <div style={{position: 'absolute', right: -10, top: -28, transform: `scale(${hk}) rotate(3deg)`, fontFamily: MONT, fontWeight: 900, fontSize: 24, color: '#14051f',
          background: GOLD, padding: '6px 16px', borderRadius: 12, boxShadow: '0 0 26px rgba(255,211,106,.9)', whiteSpace: 'nowrap'}}>🏆 {v >= 2000 ? `${mult(v)}` : 'WINNER'}</div>}
        {low && <div style={{position: 'absolute', right: 14, top: -22, transform: `scale(${hk})`, fontFamily: MONT, fontWeight: 900, fontSize: 22, color: '#fff',
          background: '#7a1f33', padding: '5px 14px', borderRadius: 10, whiteSpace: 'nowrap'}}>📉 WORST</div>}
      </div>
    );
  };

  return (
    <AbsoluteFill style={{background: NEO.deep}}>
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.voice ? 0.32 : 0.3} loop />}
      {[G - 2.4, G - 1.6, G - 0.8].map((s) => <Sequence key={s} from={Math.round(s * fps)} durationInFrames={15}><Audio src={staticFile('sfx/tick.mp3')} volume={0.8} /></Sequence>)}
      <Sequence from={Math.round(G * fps)} durationInFrames={30}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.6} /></Sequence>
      <Sequence from={Math.round((G + R) * fps)} durationInFrames={30}><Audio src={staticFile('sfx/impact.mp3')} volume={0.8} /></Sequence>
      {swaps.map((c) => <Sequence key={c} from={c} durationInFrames={15}><Audio src={staticFile('sfx/pop.wav')} volume={0.7} /></Sequence>)}
      {[0, 1, 2].map((r) => <Sequence key={r} from={Math.round((E + 0.25 + r * 0.3) * fps)} durationInFrames={24}><Audio src={staticFile(r === 0 ? 'sfx/impact.mp3' : 'sfx/thud.wav')} volume={0.8} /></Sequence>)}

      <MiamiBg t={t} dof={1} dur={p.duration} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 600, background: 'linear-gradient(rgba(8,2,22,.85) 45%, transparent)'}} />
      <Masthead P={PAL.night} label="" top={160} />
      {(p.subs ?? []).filter((s) => t >= s.a && t < s.b).map((s) => (
        <div key={s.a} style={{position: 'absolute', left: 120, width: 840, top: 1500, zIndex: 30}}><Cap text={s.text} size={44} /></div>))}{/* what the narrator says */}
      <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center'}}><Pill>STOCK RACE · {p.since ?? Math.floor(p.years[0])} → {yEnd}</Pill></div>
      <div style={{position: 'absolute', left: 50, right: 50, top: 322, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: headK(0, E + 0.2)}}>
        <NeoHead parts={['$1,000 IN\n', what, '']} size={what.length > 16 ? 84 : 100} style={{whiteSpace: 'pre-line'}} />
      </div>
      <div style={{position: 'absolute', left: 50, right: 50, top: 322, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: headK(E + 0.2, -1)}}>
        <NeoHead parts={['LOOKING BACK:\n', 'WHO WON THE MOST', '?']} size={86} style={{whiteSpace: 'pre-line'}} />
      </div>

      {/* the race */}
      {raceK > 0.01 && (
        <AbsoluteFill style={{opacity: raceK}}>
          {lines.map(card)}
          <div style={{position: 'absolute', left: 120, width: 840, top: 1370, textAlign: 'center', opacity: smooth(G - 0.2, G + 0.2, t)}}>
            <span style={{fontFamily: 'Anton', fontSize: 64, letterSpacing: 4, color: 'transparent', WebkitTextStroke: `3px ${NEO.cyan}`, textShadow: '0 0 26px rgba(79,224,255,.6)'}}>{label}</span>
          </div>
          {/* the countdown, over dimmed cards */}
          {phaseA > 0.01 && <div style={{opacity: phaseA, position: 'absolute', inset: 0, zIndex: 20}}>
            <div style={{position: 'absolute', left: 100, width: 880, top: 620, height: 740, borderRadius: 36, background: 'rgba(10,2,24,.55)'}} />
            <div style={{position: 'absolute', left: 0, width: 1080, top: 760, textAlign: 'center'}}><Cap text="Guess the winner before it starts 👇" size={46} /></div>
            {count && <div style={{position: 'absolute', left: 0, width: 1080, top: 830, textAlign: 'center', fontFamily: 'Anton', fontSize: 220, color: '#fff',
              transform: `scale(${0.6 + 0.4 * cPop})`, textShadow: '0 8px 0 #4a0832, 0 0 50px rgba(255,79,168,.85)'}}>{count}</div>}
          </div>}
          {fin && <div style={{position: 'absolute', left: 0, width: 1080, top: 940, textAlign: 'center', zIndex: 10}}>
            <span style={{display: 'inline-block', transform: `scale(${hk}) rotate(-4deg)`, fontFamily: 'Anton', fontSize: 80, letterSpacing: 4, color: '#fff', background: NEO.pink,
              padding: '2px 34px', borderRadius: 16, boxShadow: '0 0 40px rgba(255,79,168,.8), 0 10px 30px rgba(0,0,0,.6)'}}>🏁 FINAL</span></div>}
          <div style={{position: 'absolute', left: 84, right: 84, top: 1452, textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 18, color: 'rgba(255,255,255,.5)'}}>Source: {p.source}</div>
        </AbsoluteFill>
      )}

      {/* results */}
      {resK > 0.01 && (() => {
        const a = t - E, w = order[0];
        const ck = outBack(clamp01((a - 0.25) / 0.45), 1.5), num = outCubic(clamp01((a - 0.5) / 0.9));
        return (
          <AbsoluteFill style={{opacity: resK}}>
            <Glass style={{position: 'absolute', left: 84, right: 84, top: 620, height: 340, transform: `scale(${ck})`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
              <div style={{position: 'absolute', top: -26, left: '50%', transform: 'translateX(-50%)'}}><Pill style={{background: GOLD, color: '#14051f', border: 'none', boxShadow: '0 0 26px rgba(255,211,106,.7)'}}>🏆 WINNER</Pill></div>
              <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
                <Logo l={w} size={66} />
                <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 52, color: '#fff'}}>{w.name}</div>
              </div>
              <div style={{fontFamily: MONT, fontWeight: 800, fontSize: 30, color: NEO.mute, marginTop: 8}}>$1,000 would be worth</div>
              <div style={{fontFamily: 'Anton', fontSize: 110, lineHeight: 1.02, background: 'linear-gradient(180deg,#fff 0%,#ffe9b0 45%,#ffc04f 100%)', WebkitBackgroundClip: 'text',
                backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 6px 0 #12021f)'}}>{money(1000 + (w.final - 1000) * num)}</div>
            </Glass>
            {order.slice(1).map((l, i) => {
              const kk = outCubic(clamp01((a - 0.9 - i * 0.25) / 0.35)), last = i === order.length - 2;
              const pct = Math.round((l.final / 1000 - 1) * 100);
              return (
                <Glass key={l.name} radius={22} style={{position: 'absolute', left: 84, right: 84, top: 990 + i * 116, height: 100, opacity: kk, transform: `translateX(${(1 - kk) * 120}px)`,
                  background: last ? 'linear-gradient(180deg,rgba(80,10,40,.9),rgba(40,6,24,.92))' : undefined}}>
                  <div style={{display: 'flex', alignItems: 'center', gap: 20, height: '100%', padding: '0 26px'}}>
                    <div style={{fontFamily: 'Anton', fontSize: 46, color: 'rgba(255,255,255,.45)', width: 30}}>{i + 2}</div>
                    <Logo l={l} size={56} />
                    <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 34, color: '#fff', flex: 1, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{l.name}{last ? ' 📉' : ''}</div>
                    <div style={{textAlign: 'right'}}>
                      <div style={{fontFamily: 'Anton', fontSize: 46, color: '#fff', lineHeight: 1}}>{money(l.final)}</div>
                      <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 22, color: pct >= 0 ? UP : DOWN}}>{pct >= 0 ? '+' : ''}{pct}%</div>
                    </div>
                  </div>
                </Glass>
              );
            })}
            <div style={{position: 'absolute', left: 0, width: 1080, top: 1356, transform: `scale(${outBack(clamp01((a - 1.8) / 0.35), 1.8)})`}}><Cap text="Did you guess right? 👇" hot size={46} /></div>
          </AbsoluteFill>
        );
      })()}
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
