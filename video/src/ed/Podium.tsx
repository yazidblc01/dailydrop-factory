// ---------- Country race v3: the medal podium (Dec 2026 Miami night look, design E2) ----------
// The top 3 stand on a podium: each block carries a medal with the country's flag (gold, silver, bronze) and its value on the front.
// When a new country takes a podium spot, that medal flips around to the new flag, with a pop. #4 to #8 sit in a list below
// (fill bars measured against #4, so the gaps stay readable when #1 runs away), sliding when they re-sort.
// The finish: FINAL, the gold medal pulses, confetti, the list dims. Then the results card and the question.
// Same props as EdBarRace (barrace.py), so the data side doesn't change.
import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, Masthead, PAL, clamp01, lerp, outBack, outCubic, smooth, useEdFonts} from './kit';
import {Cap, Glass, MONT, MiamiBg, NEO, NeoHead, Pill, useNeoFonts} from './neo';
import type {EdBarRaceProps} from './BarRace';

const fmt = (v: number, unit: string) => {
  if (unit === 'usd_big') return v >= 1e12 ? `$${(v / 1e12).toFixed(1)}T` : `$${Math.round(v / 1e9)}B`;
  if (unit === 'people') return v >= 1e9 ? `${(v / 1e9).toFixed(2)}B` : `${Math.round(v / 1e6)}M`;
  if (unit === 'usd') return `$${Math.round(v).toLocaleString('en-US')}`;
  if (unit === 'pct') return `${v.toFixed(0)}%`;
  if (unit === 'years') return `${v.toFixed(1)} yrs`;
  if (unit === 'mt') return v >= 1000 ? `${(v / 1000).toFixed(1)} Gt` : `${Math.round(v).toLocaleString('en-US')} Mt`;
  if (unit === 'km2') return v >= 1e6 ? `${(v / 1e6).toFixed(2)}M km²` : `${Math.round(v / 1e3).toLocaleString('en-US')}K km²`;
  if (unit === 'dec') return v.toFixed(1);
  if (unit === 'pct1') return `${v.toFixed(1)}%`;
  return v.toLocaleString('en-US');
};

// medal colours: [light, dark, mid]; ribbons: [left, right]
const MED = [['#ffe28a', '#b8860b', '#ffd36a'], ['#f4f7ff', '#8d96ad', '#dfe6f5'], ['#ffc08a', '#8a4a1c', '#e0915a']];
const RIB = [['#e83a3a', '#ffffff'], ['#2f6bff', '#ffffff'], ['#2fbf71', '#ffffff']];
// the podium: [x, width, height] for places 1, 2, 3 (1 in the middle); all left of the apps' buttons
const BASE = 1150;
const POD = [[420, 240, 220], [170, 240, 160], [670, 240, 110]];
const RAD = [92, 76, 76];
const ROW0 = 1190, STEP = 50, RH = 44, SHOW = 5;    // the list: #4 to #8
const COOL = 0.5, FLIP = 0.4, SLIDE = 0.35;

const Block: React.FC<{x: number; w: number; h: number; id: number}> = ({x, w, h, id}) => (
  <svg style={{position: 'absolute', left: x, top: BASE - h - 34, overflow: 'visible'}} width={w} height={h + 34}>
    <defs>
      <linearGradient id={`fr${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a1468" /><stop offset="1" stopColor="#1a0733" /></linearGradient>
      <linearGradient id={`tp${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" stopOpacity={0.9} /><stop offset="1" stopColor="#3a1468" /></linearGradient>
    </defs>
    <polygon points={`16,0 ${w - 16},0 ${w},34 0,34`} fill={`url(#tp${id})`} />
    <rect x="0" y="34" width={w} height={h} fill={`url(#fr${id})`} />
    <rect x="0" y="34" width={w} height={h} fill="none" stroke="rgba(255,255,255,.55)" strokeWidth="2" />
    <rect x="10" y="44" width={w - 20} height="6" fill="rgba(255,255,255,.35)" />
  </svg>
);

export const EdPodium: React.FC<EdBarRaceProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useEdFonts();
  useNeoFonts();
  const N = p.years.length, C = p.countries, n = C.length;
  const end = p.hook + p.race, hold = p.hold ?? 2.4, RS = end + hold, focus = p.focus ?? 1;
  const at = (tt: number) => {
    const u = clamp01((tt - p.hook) / p.race);
    const f = u * (N - 1), i0 = Math.floor(f), i1 = Math.min(N - 1, i0 + 1), fr = f - i0;
    return C.map((c) => { const a = c.v[i0], b = c.v[i1]; return a == null && b == null ? 0 : lerp(a ?? b ?? 0, b ?? a ?? 0, fr); });
  };
  const rank = (v: number[]) => [...v.keys()].sort((a, b) => v[b] - v[a]).filter((i) => v[i] > 0);

  // the order over time: [frame it starts, the order]; a new order at most every COOL seconds, so medals never flicker
  const orders = useMemo(() => {
    const out: [number, number[]][] = [[0, rank(at(p.hook))]];
    const key = (o: number[]) => o.slice(0, 3 + SHOW).join();
    for (let fr = Math.round(p.hook * fps); fr <= Math.round(end * fps) + 1; fr++) {
      const o = rank(at(fr / fps)), last = out[out.length - 1];
      if (key(o) !== key(last[1]) && fr - last[0] >= COOL * fps) out.push([fr, o]);
    }
    return out;
  }, []);
  const k = orders.filter(([fr]) => fr <= frame).length - 1;
  const [since, ord] = orders[k], prev = k > 0 ? orders[k - 1][1] : ord;
  // a pop for each new face on the podium
  const pops = useMemo(() => orders.slice(1).filter(([, o], j) => o.slice(0, 3).join() !== orders[j][1].slice(0, 3).join()).map(([fr]) => fr), []);

  const vals = at(t);
  const u = clamp01((t - p.hook) / p.race);
  const year = Math.round(lerp(p.years[0], p.years[N - 1], u));
  const done = t >= end, fk = outBack(clamp01((t - end) / 0.3), 2);
  const raceK = 1 - smooth(RS - 0.05, RS + 0.3, t);
  const resK = smooth(RS, RS + 0.3, t) * (1 - smooth(p.outroAt - 0.2, p.outroAt, t));
  const fin = at(end), forder = rank(fin);
  // the headline: the title on two lines, the second one pink (the years go in the pill)
  const words = p.titleA.replace(/[,\s]+$/, '').toUpperCase().split(' ');
  let cut = 1;
  for (let j = 1; j < words.length; j++) if (Math.abs(words.slice(0, j).join(' ').length - words.slice(j).join(' ').length) < Math.abs(words.slice(0, cut).join(' ').length - words.slice(cut).join(' ').length)) cut = j;
  const l1 = words.slice(0, cut).join(' '), l2 = words.slice(cut).join(' ');
  const hlen = Math.max(l1.length, l2.length);
  const pk = (fr: number) => Math.max(0, 1 - (frame - fr) / (fps * 0.45));
  const lastPop = pops.filter((x) => x <= frame).pop();

  const medal = (place: number) => {
    const [x, w, h] = POD[place], R = RAD[place], m = MED[place], cy = BASE - h - 34 - R - 26, cx = x + w / 2;
    const now = ord[place], was = prev[place];
    const changed = now !== was && frame - since < FLIP * fps;
    const fl = clamp01((frame - since) / (FLIP * fps));
    const who = changed && fl < 0.5 ? was : now;
    const sx = changed ? Math.abs(Math.cos(fl * Math.PI)) : 1;
    const c = who != null ? C[who] : null;
    const pulse = done && place === 0 ? 1 + 0.06 * Math.sin((t - end) * 8) : 1;
    const ribTop = 600, ribH = cy - R - ribTop + 14;
    const v = now != null ? vals[now] : 0;
    return (
      <React.Fragment key={place}>
        <Block x={x} w={w} h={h} id={place} />
        {/* the value and name on the block front */}
        {now != null && <div style={{position: 'absolute', left: x, width: w, top: BASE - h + 10, textAlign: 'center'}}>
          <div style={{fontFamily: 'Anton', fontSize: place ? 40 : 52, color: done && place === 0 ? NEO.gold : '#fff', lineHeight: 1.05, textShadow: '0 3px 0 #12021f'}}>{fmt(v, p.unit)}</div>
          <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 16, letterSpacing: 2, color: m[2], whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', padding: '0 8px'}}>
            {C[now].name.toUpperCase()}</div>
        </div>}
        {/* the ribbon and the medal */}
        <svg style={{position: 'absolute', left: cx - 60, top: ribTop}} width={120} height={Math.max(10, ribH)}>
          <g transform={`scale(1,${Math.max(10, ribH) / 150})`}>
            <polygon points="20,0 52,0 66,150 50,150" fill={RIB[place][0]} /><polygon points="100,0 68,0 54,150 70,150" fill={RIB[place][1]} opacity={0.85} />
          </g>
        </svg>
        <div style={{position: 'absolute', left: cx - R, top: cy - R, width: 2 * R, height: 2 * R, transform: `scale(${sx * pulse * (1 + 0.12 * (lastPop !== undefined && who === now ? pk(lastPop) : 0))}, ${pulse})`,
          borderRadius: '50%', background: `radial-gradient(circle at 35% 30%, #fff 0%, ${m[0]} 25%, ${m[2]} 55%, ${m[1]} 100%)`,
          boxShadow: `0 0 ${place ? 24 : 44 + (done ? 30 : 0)}px ${m[2]}, 0 10px 24px rgba(0,0,0,.6)`, display: 'grid', placeItems: 'center'}}>
          <div style={{width: 2 * R - 26, height: 2 * R - 26, borderRadius: '50%', border: '3px solid rgba(255,255,255,.55)', display: 'grid', placeItems: 'center',
            background: `radial-gradient(circle, ${m[1]}55, transparent)`}}>
            <span style={{fontSize: R * 0.95, lineHeight: 1}}>{c ? c.flag : ''}</span>
          </div>
        </div>
      </React.Fragment>
    );
  };

  // the list #4 to #8: rows slide from their old place to the new one
  const sk = outCubic(clamp01((frame - since) / (SLIDE * fps)));
  const four = ord[3] != null ? Math.max(vals[ord[3]], 1e-9) : 1;
  const rows = ord.slice(3, 3 + SHOW).map((i, r) => {
    const pr = prev.indexOf(i) - 3, from = pr < 0 ? (prev.indexOf(i) < 0 ? SHOW : -1) : Math.min(pr, SHOW);   // off the podium: drops in from the top
    const y = ROW0 + lerp(from, r, sk) * STEP, c = C[i];
    const dim = done ? 1 - 0.55 * clamp01((t - end) / 0.3) : 1;
    return (
      <div key={c.name} style={{position: 'absolute', left: 130, width: 820, top: y, height: RH, borderRadius: 14, overflow: 'hidden', opacity: dim * (from === SHOW ? sk : 1),
        background: 'linear-gradient(90deg, rgba(40,12,72,.94), rgba(20,6,40,.92))', border: '1.5px solid rgba(255,255,255,.13)'}}>
        <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${clamp01(vals[i] / four) * 100}%`, background: `linear-gradient(90deg, ${c.color}00, ${c.color}66)`}} />
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', gap: 14, padding: '0 18px'}}>
          <span style={{fontFamily: 'Anton', fontSize: 26, color: 'rgba(255,255,255,.5)', width: 26}}>{r + 4}</span>
          <span style={{fontSize: 28, lineHeight: 1}}>{c.flag}</span>
          <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 22, color: '#fff', flex: 1, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{c.name}</span>
          <span style={{fontFamily: 'Anton', fontSize: 28, color: '#fff', textShadow: '0 2px 0 #12021f'}}>{fmt(vals[i], p.unit)}</span>
        </div>
      </div>
    );
  });

  return (
    <AbsoluteFill style={{background: NEO.deep}}>
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.voice ? 0.32 : 0.3} loop />}
      {pops.map((x) => <Sequence key={x} from={x} durationInFrames={20}><Audio src={staticFile('sfx/pop.wav')} volume={0.8} /></Sequence>)}
      <Sequence from={Math.round(end * fps)} durationInFrames={30}><Audio src={staticFile('sfx/impact.mp3')} volume={0.8} /></Sequence>
      <Sequence from={Math.round(RS * fps)} durationInFrames={30}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.6} /></Sequence>
      <Sequence from={Math.round((RS + 0.2) * fps)} durationInFrames={30}><Audio src={staticFile('sfx/impact.mp3')} volume={0.8} /></Sequence>
      {[0, 1, 2, 3].map((q) => <Sequence key={q} from={Math.round((RS + 0.8 + q * 0.25) * fps)} durationInFrames={15}><Audio src={staticFile('sfx/thud.wav')} volume={0.6} /></Sequence>)}

      <MiamiBg t={t} dof={1} dur={p.duration} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 600, background: 'linear-gradient(rgba(8,2,22,.85) 45%, transparent)'}} />
      <Masthead P={PAL.night} label="" top={160} />
      {(p.subs ?? []).filter((s) => t >= s.a && t < s.b).map((s) => (
        <div key={s.a} style={{position: 'absolute', left: 120, width: 840, top: 1500, zIndex: 30}}><Cap text={s.text} size={44} /></div>))}{/* what the narrator says */}
      <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center'}}><Pill>{p.theme} · {p.years[0]} → {p.years[N - 1]}</Pill></div>
      <div style={{position: 'absolute', left: 50, right: 50, top: 322, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: smooth(0, 0.3, t)}}>
        <NeoHead parts={[l1 + '\n', l2, '']} size={hlen > 22 ? 76 : hlen > 17 ? 88 : 100} style={{whiteSpace: 'pre-line'}} />
      </div>

      {raceK > 0.01 && (
        <AbsoluteFill style={{opacity: raceK}}>
          <div style={{position: 'absolute', right: 110, top: 596, fontFamily: 'Anton', fontSize: 64, lineHeight: 1, color: 'transparent',
            WebkitTextStroke: `3px ${done ? NEO.gold : NEO.cyan}`, textShadow: `0 0 26px ${done ? 'rgba(255,211,106,.7)' : 'rgba(79,224,255,.6)'}`}}>{year}</div>
          {[1, 2, 0].map(medal)}
          <div style={{position: 'absolute', left: 110, width: 860, top: BASE, height: 14, borderRadius: 7, background: `linear-gradient(90deg, ${NEO.cyan}, ${NEO.pink})`, boxShadow: `0 0 24px ${NEO.pink}`}} />
          {rows}
          {/* the question while it starts */}
          {t < p.hook + 0.8 && <div style={{position: 'absolute', inset: 0, zIndex: 5, opacity: smooth(0.3, 0.6, t) * (1 - smooth(p.hook + 0.4, p.hook + 0.8, t))}}>
            <div style={{position: 'absolute', left: 100, width: 880, top: 600, height: 570, borderRadius: 36, background: 'rgba(10,2,24,.6)'}} />
            <div style={{position: 'absolute', left: 0, width: 1080, top: 840, textAlign: 'center'}}><Cap text={p.ask} hot size={52} /></div></div>}
          {done && <div style={{position: 'absolute', left: 120, top: 604, zIndex: 10}}>
            <span style={{display: 'inline-block', transform: `scale(${fk}) rotate(-6deg)`, transformOrigin: 'left center', fontFamily: 'Anton', fontSize: 60, letterSpacing: 4, color: '#fff', background: NEO.pink,
              padding: '2px 34px', borderRadius: 16, boxShadow: '0 0 40px rgba(255,79,168,.8), 0 10px 30px rgba(0,0,0,.6)'}}>🏁 FINAL</span></div>}
          {done && <Confetti a={t - end} x={POD[0][0] + POD[0][1] / 2} y={700} />}
          <div style={{position: 'absolute', left: 84, right: 84, top: 1452, textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 18, color: 'rgba(255,255,255,.5)'}}>{p.source}</div>
        </AbsoluteFill>
      )}

      {/* results: the country the question was about, then the rest of the top 5, then the question */}
      {resK > 0.01 && (() => {
        const a = t - RS, fi = forder[focus - 1], c = C[fi], gold = focus === 1;
        const ck = outBack(clamp01((a - 0.15) / 0.45), 1.5), num = outCubic(clamp01((a - 0.4) / 0.9));
        const rest = forder.slice(0, 5).filter((i) => i !== fi);
        return (
          <AbsoluteFill style={{opacity: resK}}>
            <Glass style={{position: 'absolute', left: 130, width: 820, top: 620, height: 290, transform: `scale(${ck})`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
              <div style={{position: 'absolute', top: -26, left: '50%', transform: 'translateX(-50%)'}}>
                <Pill style={{background: gold ? NEO.gold : '#dfe6f5', color: '#14051f', border: 'none'}}>{gold ? '🥇 #1' : '🥈 #2'} IN {p.years[N - 1]}</Pill></div>
              <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
                <span style={{fontSize: 76, lineHeight: 1}}>{c.flag}</span>
                <div style={{fontFamily: MONT, fontWeight: 900, fontSize: c.name.length > 12 ? 44 : 54, color: '#fff', whiteSpace: 'nowrap'}}>{c.name}</div>
              </div>
              <div style={{fontFamily: 'Anton', fontSize: 104, lineHeight: 1.05, background: gold ? 'linear-gradient(180deg,#fff 0%,#ffe9b0 45%,#ffc04f 100%)' : 'linear-gradient(180deg,#fff,#c9d6ff)',
                WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 6px 0 #12021f)'}}>{fmt(fin[fi] * num, p.unit)}</div>
            </Glass>
            {rest.map((i, q) => {
              const kk = outCubic(clamp01((a - 0.8 - q * 0.25) / 0.35)), r = forder.indexOf(i) + 1, cc = C[i], top1 = r === 1;
              return (
                <Glass key={cc.name} radius={22} style={{position: 'absolute', left: 130, width: 820, top: 935 + q * 100, height: 88, opacity: kk, transform: `translateX(${(1 - kk) * 120}px)`,
                  outline: top1 ? `3px solid ${NEO.gold}` : undefined, outlineOffset: -2}}>
                  <div style={{display: 'flex', alignItems: 'center', gap: 18, height: '100%', padding: '0 26px'}}>
                    <div style={{fontFamily: 'Anton', fontSize: 42, color: top1 ? NEO.gold : 'rgba(255,255,255,.45)', width: 30}}>{r}</div>
                    <span style={{fontSize: 48, lineHeight: 1}}>{cc.flag}</span>
                    <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 34, color: '#fff', flex: 1, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{cc.name}{top1 ? ' 🏆' : ''}</div>
                    <div style={{fontFamily: 'Anton', fontSize: 44, color: top1 ? NEO.gold : '#fff'}}>{fmt(fin[i], p.unit)}</div>
                  </div>
                </Glass>
              );
            })}
            <div style={{position: 'absolute', left: 0, width: 1080, top: 1350, transform: `scale(${outBack(clamp01((a - 1.8) / 0.35), 1.8)})`}}><Cap text={p.endAsk} hot size={44} /></div>
            <Confetti a={a - 0.4} x={480} y={640} />
          </AbsoluteFill>
        );
      })()}
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};

const Confetti: React.FC<{a: number; x: number; y: number}> = ({a, x, y}) => (
  <>{Array.from({length: 46}, (_, i) => {
    if (a < 0) return null;
    const r1 = Math.sin(i * 91.7) * 0.5 + 0.5, r2 = Math.sin(i * 37.3) * 0.5 + 0.5, r3 = Math.sin(i * 13.1) * 0.5 + 0.5;
    const px = x + (r1 - 0.5) * 900 * outCubic(Math.min(1, a / 0.6)), py = y - 200 * outCubic(Math.min(1, a / 0.5)) + 900 * a * a * (0.6 + r2);
    const cols = ['#ffd36a', '#ff4fa8', '#3dff9a', '#4fe0ff', '#fff'];
    return <div key={i} style={{position: 'absolute', left: px, top: py, width: 14, height: 24, background: cols[i % 5], borderRadius: 3, zIndex: 12,
      transform: `rotate(${(r3 * 720 + a * 400) % 360}deg)`, opacity: 1 - clamp01((a - 1.6) / 0.6)}} />;
  })}</>
);
