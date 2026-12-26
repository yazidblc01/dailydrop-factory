// ---------- Explainer engine (engine/explain.py builds the props) ----------
// The same storytelling as the map reels (MapV), on any canvas: a world of elements (paths, shapes, text, arrows, counters,
// spinning groups, a dot that travels along a route) and a story in beats. Each beat moves the camera (optional 3D tilt),
// swaps the headline (3D type, one word in pink), shows its caption, reveals elements (fade, draw-on, wipe, pop),
// pulses some, hides others, and can slam a stat card that counts up. Layout matches MapV: headline 250-520 on a dark fade,
// stat card 1460-1690, caption under it.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, Masthead, PAL, SAFE, clamp01, lerp, outBack, outCubic, smooth, useEdFonts} from './kit';
import {Cap, Glass, MAPFILL, MONT, MiamiBg, NEO, NeoHead, Pill, remap, useNeoFonts} from './neo';

type El = {id: string; type: string; anim?: string; dur?: number; delay?: number; [k: string]: any};
type Card = {big: string; line: string; myth?: string; src?: string};
type Beat = {say: string; head: [string, string, string]; cam: [number, number, number]; tilt?: number; show?: string[]; hide?: string[];
  pulse?: string[]; card?: Card; ask?: boolean; stagger?: number; start: number; end: number};
export type EdExplainProps = {els: El[]; base: string[]; beats: Beat[]; theme: {bg: string; accent: string; fade: string; stars?: boolean};
  voice: string | null; music: string | null; outroAt: number; duration: number;
  series?: string};   // series: a small tag on the masthead's right, e.g. 'LEONIDA VS REAL LIFE · EP 1'

const CX = 540, CY = 1020, INK = '#111';
const ANTON = 'Anton';
const FONT: Record<string, string> = {anton: ANTON, sans: MONT, serif: 'Fraunces'};

const useExtraFonts = () => {
  const [handle] = useState(() => delayRender('explain fonts'));
  useEffect(() => {
    const faces = [new FontFace(ANTON, `url(${staticFile('fonts/anton-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace('Inter', `url(${staticFile('fonts/inter-latin-900-normal.woff2')})`, {weight: '900'})];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => (document.fonts as any).add(f)); continueRender(handle); });
  }, [handle]);
};

// "−$526", "5.26%", "380,010", "5M": prefix, number, decimals, suffix
const parseNum = (s: string) => {
  const m = s.match(/^([^\d]*)([\d,]*\.?\d+)(.*)$/);
  if (!m) return null;
  const raw = m[2].replace(/,/g, '');
  return {pre: m[1], n: parseFloat(raw), dec: raw.includes('.') ? raw.split('.')[1].length : 0, comma: m[2].includes(','), suf: m[3]};
};
const fmtNum = (v: number, dec: number, comma: boolean) => comma ? v.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec}) : v.toFixed(dec);

// a point along a polyline, k in 0..1
const along = (pts: [number, number][], k: number): [number, number] => {
  const seg = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
  const total = seg.reduce((a, b) => a + b, 0);
  let d = clamp01(k) * total;
  for (let i = 0; i < seg.length; i++) {
    if (d <= seg[i] || i === seg.length - 1) { const f = seg[i] ? d / seg[i] : 0; return [lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)]; }
    d -= seg[i];
  }
  return pts[pts.length - 1];
};

export const EdExplain: React.FC<EdExplainProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useEdFonts();
  useExtraFonts();
  useNeoFonts();
  const B = p.beats;
  // the map canvases sit on a tilted map table (a plate with a glowing coast); the others float on the night backdrop
  const isMap = p.els.some((e) => e.id === 'focusland');
  const ACC = isMap ? NEO.cyan : NEO.pink;
  const found = B.findIndex((b) => t < b.end);
  const bi = found === -1 ? B.length - 1 : found;
  const cur = B[bi], prev = B[Math.max(0, bi - 1)];
  const since = t - cur.start;
  const mv = bi === 0 ? 1 : smooth(0, 1.1, since);
  const drift = 1 + 0.012 * Math.max(0, since);
  const z = lerp(prev.cam[2], cur.cam[2], mv) * drift;
  const cx = lerp(prev.cam[0], cur.cam[0], mv), cy = lerp(prev.cam[1], cur.cam[1], mv);
  const tilt = lerp(prev.tilt ?? 0, cur.tilt ?? 0, mv) + (isMap ? 14 : 0);
  const fade = 1 - smooth(p.outroAt - 0.2, p.outroAt, t);
  const intro = smooth(0, 0.8, t);

  // when each element appears (its first beat's start, plus its delay and the beat's stagger) and leaves
  const appear: Record<string, number> = {}, leave: Record<string, number> = {};
  p.base.forEach((id) => (appear[id] = 0));
  B.forEach((b) => {
    (b.show ?? []).forEach((id, i) => { if (!(id in appear)) appear[id] = b.start + 0.25 + i * (b.stagger ?? 0.12); });
    (b.hide ?? []).forEach((id) => { if (id in appear && !(id in leave) && appear[id] < b.start + 0.01) leave[id] = b.start; });
  });
  const pulseOn = new Set(cur.pulse ?? []);
  const sw = (w: number) => w / z;

  const render = (e: El): React.ReactNode => {
    const a0 = (appear[e.id] ?? Infinity) + (e.delay ?? 0);
    if (t < a0) return null;
    if ((e.minz && z < e.minz) || (e.maxz && z >= e.maxz)) return null;   // labels that only make sense zoomed in (or out)
    const dur = e.dur ?? (e.anim === 'draw' || e.anim === 'wipe' ? 1.1 : 0.35);
    const k = clamp01((t - a0) / dur);
    const out = e.id in leave ? 1 - smooth(leave[e.id], leave[e.id] + 0.4, t) : 1;
    if (out <= 0) return null;
    const anim = e.anim ?? 'fade';
    const op = (anim === 'fade' ? smooth(0, 1, k) : anim === 'pop' ? clamp01(k * 3) : 1) * out * (e.opacity ?? 1);
    const pulse = pulseOn.has(e.id) ? Math.sin((t - cur.start) * 6) : null;
    const glow = pulse !== null ? 'url(#glow)' : e.glow ? 'url(#glow)' : undefined;
    const c = e.c ?? [e.cx ?? e.x ?? 0, e.cy ?? e.y ?? 0];
    const pop = anim === 'pop' ? outBack(k, 2.2) : 1;
    const ps = pulse !== null ? 1 + 0.04 * (pulse + 1) : 1;
    const wrap = (node: React.ReactNode) => (pop !== 1 || ps !== 1)
      ? <g key={e.id} transform={`translate(${c[0]},${c[1]}) scale(${pop * ps}) translate(${-c[0]},${-c[1]})`} opacity={op}>{node}</g>
      : <g key={e.id} opacity={op}>{node}</g>;
    const stroke = remap(e.stroke ?? 'none', 'stroke')!, strokeW = e.sw ?? 0;
    const fillOf = (f: string | undefined) => remap(f === '#FFD23F' && isMap ? NEO.cyan : f, 'fill');
    switch (e.type) {
      case 'path': {
        const draw = anim === 'draw' ? {pathLength: 1, style: {strokeDasharray: 1, strokeDashoffset: 1 - smooth(0, 1, k)}} : {};
        const focus = e.id === 'focusland';
        const fill = e.hatch ? 'url(#hatch)' : focus ? 'url(#sunland)' : MAPFILL[e.id] ?? fillOf(e.fill ?? 'none');
        const pstroke = focus ? '#fff4dc' : e.id === 'land' ? 'rgba(255,150,220,.45)' : e.hatch && isMap ? NEO.cyan : stroke;
        const neon = focus ? <path d={e.d} fill="none" stroke={NEO.pink} strokeWidth={14} filter="url(#neon)" opacity={0.95} /> : null;
        const body = <path d={e.d} fill={fill} fillOpacity={anim === 'draw' ? smooth(0.6, 1, k) * (e.fillOpacity ?? 1) : e.fillOpacity ?? 1} stroke={pstroke}
          strokeWidth={focus ? 3 : strokeW} strokeLinecap="round" strokeLinejoin="round" filter={glow} {...(draw as any)} />;
        const raised = e.raised ? <>
          <path d={e.d} fill="#000" opacity={0.5} transform="translate(6,14)" filter="url(#shadow)" />
          <path d={e.d} fill="#2a0a3a" transform="translate(0,7)" /></> : null;
        const tex = neon;
        if (anim === 'wipe') {
          const w = smooth(0, 1, k);
          return <g key={e.id} opacity={out}><clipPath id={`w_${e.id}`}><rect x={e.wipe?.[0] ?? -2000} y={-4000} width={(e.wipe?.[1] ?? 3080) * w} height={12000} /></clipPath>
            <g clipPath={`url(#w_${e.id})`}>{raised}{body}{tex}</g></g>;
        }
        return wrap(<>{raised}{body}{tex}</>);
      }
      case 'circle': {
        const rr = e.ss ? e.r / Math.sqrt(z) : e.r;      // ss: dots grow only a little when the camera zooms in
        if (e.id.startsWith('pin_'))          // map pins: a glowing pink dot with a white ring
          return wrap(<circle cx={e.cx} cy={e.cy} r={rr} fill={NEO.pink} stroke="#fff" strokeWidth={strokeW} filter="url(#glow)" />);
        return wrap(<circle cx={e.cx} cy={e.cy} r={rr} fill={fillOf(e.fill ?? 'none')} stroke={stroke} strokeWidth={e.ss ? strokeW / z : strokeW} filter={glow} />);
      }
      case 'rect':
        return wrap(<rect x={e.x} y={e.y} width={anim === 'grow' ? e.w * smooth(0, 1, k) : e.w} height={e.h} rx={e.rx ?? 0} fill={fillOf(e.fill ?? 'none')} stroke={stroke}
          strokeWidth={strokeW} filter={glow} />);
      case 'text': {
        const sz = e.ss ? e.size / z : e.size;    // ss: a constant size on screen, whatever the zoom
        return wrap(<text x={e.x + (e.ss && e.dx ? e.dx / z : 0)} y={e.y + (e.ss ? (e.dy ?? 0) / z : 0)} textAnchor={e.anchor ?? 'middle'} fontFamily={FONT[e.font ?? 'sans']} fontWeight={e.weight ?? 800} fontSize={sz}
          letterSpacing={(e.track ?? 0) * sz / e.size} fill={remap(e.fill ?? '#fff', 'text')} stroke={remap(e.halo ?? 'none', 'halo')} strokeWidth={e.halo ? sz * 0.18 : 0} paintOrder="stroke"
          fontStyle={e.italic ? 'italic' : 'normal'}>{e.text}</text>);
      }
      case 'counter': {
        const kk = outCubic(clamp01((t - a0) / (e.dur ?? 1.2)));
        const v = lerp(e.from, e.to, kk);
        return wrap(<text x={e.x} y={e.y} textAnchor={e.anchor ?? 'middle'} fontFamily={FONT[e.font ?? 'anton']} fontSize={e.size} fill={remap(e.fill ?? '#fff', 'text')}
          stroke={remap(e.halo ?? 'none', 'halo')} strokeWidth={e.halo ? e.size * 0.12 : 0} paintOrder="stroke">{e.prefix ?? ''}{fmtNum(v, e.dec ?? 0, e.comma ?? true)}{e.suffix ?? ''}</text>);
      }
      case 'arrow': {
        const d = smooth(0, 1, k);
        return <g key={e.id} opacity={out}><path d={e.d} fill="none" stroke={remap(e.stroke ?? '#fff', 'stroke')} strokeWidth={e.sw ?? 6} strokeLinecap="round" pathLength={1}
          style={{strokeDasharray: 1, strokeDashoffset: 1 - d}} markerEnd={d > 0.97 ? `url(#head_${e.head ?? 'w'})` : undefined} filter={glow} /></g>;
      }
      case 'mover': {
        const [x, y] = along(e.pts, smooth(0, 1, clamp01((t - a0) / (e.dur ?? 1.5))));
        return <g key={e.id} opacity={out}><circle cx={x} cy={y} r={e.r * 1.9} fill={fillOf(e.fill)} opacity={0.3} /><circle cx={x} cy={y} r={e.r} fill={fillOf(e.fill)} stroke="#fff" strokeWidth={3} /></g>;
      }
      case 'group': {
        const rot = (e.spin ?? 0) * (t - a0) + (e.rot ?? 0);
        const kids = (e.children as El[]).map((ch, i) => <React.Fragment key={i}>{render({...ch, id: e.id, anim: 'none', delay: 0, opacity: ch.opacity})}</React.Fragment>);
        return wrap(<g transform={`rotate(${rot} ${e.cx} ${e.cy})`}>{kids}</g>);
      }
      case 'emoji':
        return wrap(<text x={e.x} y={e.y} textAnchor="middle" dominantBaseline="central" fontSize={e.size}>{e.text}</text>);
      default:
        return null;
    }
  };

  // sounds: a whoosh when the camera moves, a pop per reveal (a few), a tick for draw-ons, an impact per card, a ding on the question
  const sfx: [number, string, number][] = [[0.15, 'sfx/news_whoosh.mp3', 0.5]];
  B.forEach((b, i) => {
    if (i && (b.cam[0] !== B[i - 1].cam[0] || b.cam[1] !== B[i - 1].cam[1] || b.cam[2] !== B[i - 1].cam[2])) sfx.push([b.start, 'sfx/whoosh.mp3', 0.4]);
    if ((b.show ?? []).length) sfx.push([b.start + 0.25, 'sfx/pop.wav', 0.4]);
    if (b.card) sfx.push([b.start + 0.45, 'sfx/news_impact.mp3', 0.8]);
    if (b.ask) sfx.push([b.start + 0.2, 'sfx/news_ding.mp3', 0.6]);
  });

  const hs = bi === 0 ? t - 0.15 : since;
  const head = cur.head, hk = clamp01((hs - 0.05) / 0.3);
  const card = cur.card;
  const ck = card ? outBack(clamp01((since - 0.45) / 0.3), 1.6) : 0;
  const num = card ? parseNum(card.big) : null;
  const counted = num ? `${num.pre}${fmtNum(num.n * outCubic(clamp01((since - 0.5) / 0.7)), num.dec, num.comma)}${num.suf}` : card?.big;

  const PL = {x: 14, y: 590, w: 1052, h: 740};   // Dec 15: bigger table (ends 1330); the card + caption now sit lower, under it (overlays ignored)
  const MZ = isMap ? 0.82 : 1, MY = isMap ? 960 : CY;   // maps: the subject bigger, centred on the taller table   // maps: a bit smaller and higher, centred on the table
  const hlen = head.join('').length;
  const scene = (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={isMap ? {position: 'absolute', left: -PL.x, top: -PL.y} : undefined}>
      <defs>
        <filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur stdDeviation="9" /></filter>
        <filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        <filter id="neon" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7" /></filter>
        <linearGradient id="sunland" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffe09a" /><stop offset=".55" stopColor="#ffa06e" /><stop offset="1" stopColor="#ff6a90" /></linearGradient>
        <pattern id="hatch" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="16" height="16" fill={ACC} fillOpacity={0.3} /><rect width="6" height="16" fill={ACC} fillOpacity={0.9} /></pattern>
        {[['w', '#fff'], ['a', NEO.pink], ['k', '#ffd6ec']].map(([n, c]) => (
          <marker key={n} id={`head_${n}`} viewBox="0 0 10 10" refX="6" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 Z" fill={c} /></marker>))}
      </defs>
      <g transform={`translate(${CX},${MY}) scale(${z * MZ}) translate(${-cx},${-cy})`}>
        {p.els.filter((e) => !e.fixed).map(render)}
      </g>
    </svg>
  );

  return (
    <AbsoluteFill style={{background: NEO.deep, overflow: 'hidden'}}>
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.voice ? 0.32 : 0.26} loop />}
      {sfx.map(([at, f, v], i) => <Sequence key={i} from={Math.max(0, Math.round(at * fps))} durationInFrames={30}><Audio src={staticFile(f)} volume={v} /></Sequence>)}

      <MiamiBg t={t} dof={1} dur={p.duration} />
      {!isMap && <AbsoluteFill style={{background: `rgba(10,2,24,${(p as any).gp ? 0.12 : 0.42})`}} />}{/* charts float on the scene: dim the sun behind them */}

      {/* Dec 25: maps are 84% so the stat card and the subtitle fit under them, above the app's own caption (y 1540 on a phone) */}
      <AbsoluteFill style={{opacity: fade * intro, perspective: 1800, perspectiveOrigin: '50% 40%', ...(isMap ? {transform: 'scale(0.84)', transformOrigin: '540px 580px'} : {})}}>
        <AbsoluteFill style={{transform: `rotateX(${tilt}deg)`, transformOrigin: isMap ? '50% 46%' : '50% 60%'}}>
          {isMap ? <>
            {/* the table: an extruded edge under a plate with a glowing pink-to-cyan rim */}
            <div style={{position: 'absolute', left: PL.x, top: PL.y + 20, width: PL.w, height: PL.h, borderRadius: 44, background: 'linear-gradient(#a8346a, #4a0f33)',
              boxShadow: '0 50px 90px rgba(0,0,0,.7)'}} />
            <div style={{position: 'absolute', left: PL.x, top: PL.y, width: PL.w, height: PL.h, borderRadius: 44, overflow: 'hidden', background: '#12052a'}}>
              {scene}
              <div style={{position: 'absolute', inset: 0, backgroundImage: 'linear-gradient(rgba(170,130,255,.10) 1.5px, transparent 1.5px), linear-gradient(90deg, rgba(170,130,255,.10) 1.5px, transparent 1.5px)',
                backgroundSize: '48px 48px'}} />
              <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 45%, transparent 60%, rgba(8,2,20,.55) 100%)'}} />
            </div>
            <Glass radius={44} style={{position: 'absolute', left: PL.x, top: PL.y, width: PL.w, height: PL.h, background: 'transparent', boxShadow: '0 0 40px rgba(255,79,168,.35)'}} />
          </> : scene}
        </AbsoluteFill>
        {/* screen-fixed elements (year stamps, timers): not moved by the camera */}
        <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', left: 0, top: 0}}>{p.els.filter((e) => e.fixed).map(render)}</svg>
      </AbsoluteFill>

      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 620, background: 'linear-gradient(rgba(8,2,22,.97) 58%, transparent)', opacity: fade}} />
      <Masthead P={PAL.night} label="" top={160} />
      {p.series && <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center', opacity: fade}}><Pill cyan>{p.series}</Pill></div>}
      <div style={{position: 'absolute', left: 60, right: 60, top: p.series ? 322 : 282, height: 250, display: 'flex', alignItems: 'center', justifyContent: 'center',
        opacity: hk * fade, transform: `translateY(${(1 - outCubic(hk)) * 24}px)`}}>
        <NeoHead parts={head} size={hlen > 22 ? 92 : 108} />
      </div>

      {/* the stat card and the subtitle, stacked and anchored above the apps' caption area (SAFE.bottom): never hidden, never overlapping */}
      {isMap && <div style={{position: 'absolute', left: 0, right: 0, top: 1190, bottom: 0, background: 'linear-gradient(transparent, rgba(8,2,22,.88) 18%)', opacity: fade}} />}{/* a dark band: captions never sit on the busy scene */}
      <div style={{position: 'absolute', left: 70, right: 70, bottom: isMap ? 400 : 1920 - SAFE.bottom, display: 'flex', flexDirection: 'column', alignItems: 'stretch', gap: 22}}>
        {card && ck > 0 && (
          <Glass style={{padding: isMap ? '14px 26px' : '26px 34px', opacity: fade, transform: `scale(${ck})`, transformOrigin: '50% 100%'}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 28}}>
              <div style={{fontFamily: ANTON, fontSize: isMap ? (counted && counted.length > 6 ? 64 : 84) : counted && counted.length > 6 ? 110 : 150, lineHeight: 0.95, whiteSpace: 'nowrap',
                background: 'linear-gradient(180deg,#fff 0%,#ffe1f0 45%,#ff6fb6 100%)', WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent',
                filter: 'drop-shadow(0 6px 0 #12021f)'}}>{counted}</div>
              <div style={{fontFamily: MONT, fontWeight: 800, fontSize: isMap ? 26 : (card.line || '').length > 34 ? 30 : 36, lineHeight: 1.22, color: '#fff'}}>{card.line}</div>
            </div>
            {(card.myth || card.src) && <div style={{marginTop: isMap ? 4 : 12, display: 'flex', alignItems: 'center', gap: 18, fontFamily: MONT, fontWeight: 800, fontSize: isMap ? 17 : 22, letterSpacing: 1, color: NEO.mute}}>
              {card.myth && <span style={{position: 'relative', fontFamily: ANTON, fontSize: isMap ? 36 : 52, color: '#ff5c7a'}}>{card.myth}
                <span style={{position: 'absolute', left: -6, top: '52%', height: 7, background: '#ff5c7a', boxShadow: '0 0 12px #ff5c7a', width: `${smooth(1.2, 1.5, since) * 112}%`}} /></span>}
              {card.src && <span>SOURCE: {card.src.toUpperCase()}</span>}</div>}
          </Glass>
        )}
        <div style={{opacity: smooth(0, 0.2, since) * fade}}><Cap text={cur.say} hot={cur.ask} size={card ? 38 : 42} /></div>
      </div>
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
