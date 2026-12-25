// ---------- The Vice Stories design system (Dec 2026): Miami night ----------
// One look for every format: the Miami night scene (sky, sliced sun, Art Deco skyline, neon, palms, water) as a backdrop,
// blurred and dimmed behind content (depth of field), 3D extruded Anton headlines (white, the key word pink), a pill for
// the series or format name, glass panels with a pink-to-cyan border, and white captions with a pink highlight.
// The scene is pre-rendered (public/neo/miami.jpg, miami_dof.jpg): thousands of SVG leaves per frame would be slow.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Sequence, continueRender, delayRender, getInputProps, staticFile, useVideoConfig} from 'remotion';

export const NEO = {pink: '#ff4fa8', cyan: '#4fe0ff', gold: '#ffd36a', ink: '#14052a', deep: '#0e0320', glass: 'rgba(30,8,56,0.84)', mute: '#c9a6ff'};
export const MONT = 'Montserrat';

export const useNeoFonts = () => {
  const [handle] = useState(() => delayRender('neo fonts'));
  useEffect(() => {
    const faces = [new FontFace('Anton', `url(${staticFile('fonts/anton-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace(MONT, `url(${staticFile('fonts/montserrat-800.ttf')})`, {weight: '800'}),
      new FontFace(MONT, `url(${staticFile('fonts/montserrat-900.ttf')})`, {weight: '900'})];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => (document.fonts as any).add(f)); continueRender(handle); })
      .catch(() => continueRender(handle));
  }, [handle]);
};

// the scene; dof 0..1 cross-fades to the blurred, dimmed version (content on top); a slow push-in keeps it alive
// Dec 23 2026 test: clean GTA 6 gameplay from the bank instead of the Miami scene, when the props carry gp (files under public/)
// and gpStyle: A = heavy blur, dimmed, violet tint (content reads like today); C = sharp, lightly dimmed (the glass panels and the
// map plate become cards over live gameplay); D = light blur, darker (gameplay clearly visible, text still reads).
const GP_SEG = 17;
const GameBg: React.FC<{files: string[]; look: string}> = ({files, look}) => {
  const {fps, durationInFrames} = useVideoConfig();
  const seg = GP_SEG * fps, n = Math.ceil(durationInFrames / seg);
  const filter = look === 'A' ? 'blur(16px) brightness(0.5) saturate(1.15)' : look === 'C' ? 'brightness(0.97)' : 'blur(3px) brightness(0.6)';
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      {Array.from({length: n}).map((_, i) => (
        <Sequence key={i} from={i * seg} durationInFrames={seg} layout="none">
          <AbsoluteFill><OffthreadVideo src={staticFile(files[i % files.length])} muted
            style={{width: 1080, height: 1920, objectFit: 'cover', filter, transform: look === 'A' ? 'scale(1.1)' : undefined}} /></AbsoluteFill>
        </Sequence>
      ))}
      {look === 'A' && <AbsoluteFill style={{background: 'rgba(25,0,45,0.32)'}} />}
    </AbsoluteFill>
  );
};

export const MiamiBg: React.FC<{t: number; dof?: number; dur?: number}> = ({t, dof = 1, dur = 40}) => {
  const ip = getInputProps() as any;
  if (ip && Array.isArray(ip.gp) && ip.gp.length) return <GameBg files={ip.gp} look={ip.gpStyle || 'D'} />;
  const z = 1 + 0.05 * Math.min(1, t / dur);
  const st: React.CSSProperties = {position: 'absolute', inset: 0, width: 1080, height: 1920, transform: `scale(${z})`, transformOrigin: '50% 62%'};
  return (
    <AbsoluteFill style={{background: NEO.deep}}>
      {dof < 1 && <Img src={staticFile('neo/miami.jpg')} style={st} />}
      {dof > 0 && <Img src={staticFile('neo/miami_dof.jpg')} style={{...st, opacity: dof}} />}
    </AbsoluteFill>
  );
};

// the extruded headline: 9 layers of violet under white, magenta under pink
const EXT_W = '0 1px 0 #d9d2ff,0 2px 0 #b9a9f0,0 3px 0 #8f78d8,0 4px 0 #6d52c0,0 5px 0 #5a3fa8,0 6px 0 #48308f,0 7px 0 #3a2577,0 8px 0 #2c1a5e,0 9px 0 #1f1146,0 16px 24px rgba(0,0,0,.6)';
const EXT_P = '0 1px 0 #ff8cc8,0 2px 0 #ff6ab6,0 3px 0 #ec3d98,0 4px 0 #d32a84,0 5px 0 #b81f72,0 6px 0 #9c1762,0 7px 0 #801152,0 8px 0 #640c42,0 9px 0 #4a0832,0 0 40px rgba(255,45,143,.65),0 16px 24px rgba(0,0,0,.6)';
export const NeoHead: React.FC<{parts: [string, string, string]; size: number; style?: React.CSSProperties}> = ({parts, size, style}) => (
  <div style={{fontFamily: 'Anton', fontSize: size, lineHeight: 1.02, color: '#fff', textAlign: 'center', letterSpacing: 0.5, textShadow: EXT_W, ...style}}>
    {parts[0]}<span style={{color: NEO.pink, textShadow: EXT_P}}>{parts[1]}</span>{parts[2]}
  </div>
);

export const Pill: React.FC<{children: React.ReactNode; cyan?: boolean; style?: React.CSSProperties}> = ({children, cyan, style}) => (
  <div style={{display: 'inline-block', whiteSpace: 'nowrap', fontFamily: MONT, fontWeight: 900, fontSize: 23, letterSpacing: 4, padding: '9px 20px', borderRadius: 999,
    color: cyan ? '#d8f6ff' : '#ffe0f0',
    background: cyan ? 'linear-gradient(90deg,rgba(79,224,255,.25),rgba(160,110,255,.22))' : 'linear-gradient(90deg,rgba(255,79,168,.28),rgba(255,140,90,.22))',
    border: `1.5px solid ${cyan ? 'rgba(130,230,255,.6)' : 'rgba(255,150,200,.6)'}`, boxShadow: `0 0 22px ${cyan ? 'rgba(79,224,255,.35)' : 'rgba(255,79,168,.35)'}`, ...style}}>{children}</div>
);

// a glass panel: dark violet glass, a pink-to-cyan border, a soft shadow
export const Glass: React.FC<{style?: React.CSSProperties; radius?: number; children?: React.ReactNode}> = ({style, radius = 32, children}) => (
  <div style={{position: 'relative', borderRadius: radius, background: 'linear-gradient(180deg,rgba(36,10,64,.88),rgba(14,4,28,.92))',
    boxShadow: '0 30px 80px rgba(0,0,0,.6), inset 0 1px 0 rgba(255,255,255,.12)', ...style}}>
    <div style={{position: 'absolute', inset: 0, borderRadius: radius, padding: 2.5, pointerEvents: 'none',
      background: 'linear-gradient(135deg,rgba(255,120,200,.95),rgba(255,255,255,.06) 42%,rgba(80,220,255,.8))',
      WebkitMask: 'linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)', WebkitMaskComposite: 'xor', maskComposite: 'exclude'} as React.CSSProperties} />
    {children}
  </div>
);

// the caption: white Montserrat on a dark shadow; hot = the whole line on a pink highlight (the closing question)
export const Cap: React.FC<{text: string; hot?: boolean; size?: number}> = ({text, hot, size = 42}) => (
  <div style={{textAlign: 'center', fontFamily: MONT, fontWeight: 900, fontSize: size, lineHeight: 1.25, color: '#fff', textShadow: hot ? 'none' : '0 3px 0 #12021f, 0 0 18px rgba(0,0,0,.8)'}}>
    {hot ? <span style={{color: NEO.ink, background: NEO.pink, padding: '2px 12px', borderRadius: 8, boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone',
      boxShadow: '0 0 24px rgba(255,79,168,.6)'}}>{text}</span> : text}
  </div>
);

// ---------- colour remap for canvases drawn for the old paper/navy looks ----------
// The Python canvases keep their colours; on the night backdrop dark ink turns light, paper turns to glass, yellow turns pink.
const DARK = new Set(['#111', '#111111', '#141414', '#1d1a22', '#222', '#2a2a2a', '#333', '#3a2a22', '#3b3326', '#5f5340', '#0b1c2b', '#232a38', '#14334b']);
const LIGHT = new Set(['#fff', '#ffffff', '#efe9dd', '#f3ecdd', '#eeeeee', '#ddd', '#ccc', '#c9c9c9', '#fff8ea', '#e7dfcf']);
const SWAP: Record<string, string> = {'#ffd23f': NEO.pink, '#ff4f5e': NEO.pink, '#e0263c': '#ff5c7a', '#c8102e': '#ff5c7a', '#7fd3ff': NEO.cyan, '#9fd3ff': NEO.cyan,
  '#59637a': 'rgba(255,140,210,.55)', '#1e9e55': '#2fd47f', '#2e86de': '#5aa8ff'};
export type Role = 'fill' | 'stroke' | 'text' | 'halo';
export const remap = (c: string | undefined, role: Role): string | undefined => {
  if (!c || c === 'none' || c.startsWith('url(')) return c;
  const k = c.toLowerCase();
  if (role === 'halo') return k.startsWith('rgba') || DARK.has(k) || LIGHT.has(k) ? 'rgba(14,3,32,0.85)' : c;
  if (role === 'text') return DARK.has(k) || LIGHT.has(k) ? '#fff' : SWAP[k] ?? c;
  if (role === 'stroke') return DARK.has(k) ? '#ffd6ec' : LIGHT.has(k) ? 'rgba(255,255,255,.9)' : SWAP[k] ?? c;
  if (k === '#232a38') return 'rgba(40,12,72,.9)';
  return DARK.has(k) ? '#1a0833' : LIGHT.has(k) ? '#2a1050' : SWAP[k] ?? c;
};
// the map: night sea bands, plum land, the focus country in sunset gold-to-pink with a neon coast
export const MAPFILL: Record<string, string> = {sea0: '#2c1060', sea1: '#230c50', sea2: '#1b0942', sea3: '#140634', lakes: '#3a1a7a', land: '#4a1f62'};
