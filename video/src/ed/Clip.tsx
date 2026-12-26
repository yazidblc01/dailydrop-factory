// ---------- Stream clips: streamers' GTA 6 Twitch moments as Vice Stories verticals ----------
// A reel is a list of segments played back to back:
//   single clip:      [cold open: 1 s of the peak] + [the trimmed moment]
//   streamers react:  [the same moment from 2 or 3 streamers], each labelled with the streamer's name
// Each segment: facecam on top and the game below (cut out of the streamer's layout), or the game framed on a
// blurred backdrop when there's no facecam. Hook on the seam, word-by-word captions, a punch-in on the peak reaction,
// the streamer's credit, then the follow card.
import React from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Follow, VICE, LogoOutro, SANS, MONO, clamp01, outBack, useEdFonts} from './kit';
import {MONT, NEO, NeoHead, useNeoFonts} from './neo';

// the streamer's credit: a glass pill with a Twitch-purple dot (Dec 2026 look)
const Credit: React.FC<{text: string; size?: number}> = ({text, size = 21}) => (
  <span style={{display: 'inline-flex', alignItems: 'center', gap: 9, fontFamily: MONT, fontWeight: 800, fontSize: size, letterSpacing: 0.5, padding: '7px 16px', borderRadius: 999,
    background: 'rgba(20,6,40,0.82)', border: '1.5px solid rgba(255,255,255,.18)', color: '#fff', whiteSpace: 'nowrap'}}>
    <span style={{width: 12, height: 12, borderRadius: 6, background: '#a970ff', boxShadow: '0 0 10px #a970ff'}} />{text.replace(/^🎥\s*/, '')}</span>
);

type Box = {x: number; y: number; w: number; h: number};   // fractions of the source frame
type Word = {w: string; start: number; end: number};       // seconds into the segment
export type Seg = {src: string; srcW: number; srcH: number; from: number; dur: number;   // from: seconds into the source
  facecam?: Box | null; gamebox?: Box | null; star?: 'reaction' | 'gameplay'; peak?: number | null;
  words?: Word[]; credit: string; label?: string; flash?: boolean; face?: boolean;   // face: a real human facecam (not an avatar)
  blurs?: {t0: number; t1: number; x: number; y: number; w: number; h: number}[];   // nudity to blur: segment seconds, source fractions
  card?: Box | null; view?: Box | null;   // w2: the face (a square) and the part of the game shown, found by engine/webcam.py
  layout?: 'crop' | 'zoom' | 'w2'; bg?: string | null};   // bg: the small pre-blurred background video (zoom layout)   // crop: the game fills the screen; zoom: the whole game width in a band, the facecam large on top
export type EdClipProps = {segs: Seg[]; hook: string; badge: string; duration: number; follow?: Follow; react?: boolean;
  setup?: string; setupAt?: number};   // setup: one line of context shown for the first seconds of the story

const FPS = 30;

// a window of width W x height H showing the region r of the source, filled edge to edge
export const Win: React.FC<{s: Seg; r: Box; W: number; H: number; top: number; blur?: boolean; muted?: boolean; zoom?: number; t?: number}> =
  ({s, r, W, H, top, blur, muted, zoom = 1, t}) => {
  const k = Math.max(W / (r.w * s.srcW), H / (r.h * s.srcH)) * zoom;
  const vw = s.srcW * k, vh = s.srcH * k;
  const left = -r.x * vw + (W - r.w * vw) / 2, vtop = -r.y * vh + (H - r.h * vh) / 2;
  return (
    <div style={{position: 'absolute', left: 0, top, width: W, height: H, overflow: 'hidden'}}>
      <OffthreadVideo src={staticFile(s.src)} muted={muted} startFrom={Math.round(s.from * FPS)}
        style={{position: 'absolute', left, top: vtop, width: vw, height: vh, filter: blur ? 'blur(40px) brightness(0.45)' : undefined}} />
      {t != null && (s.blurs ?? []).filter((b) => t >= b.t0 && t <= b.t1).map((b, i) => (
        <div key={i} style={{position: 'absolute', left: left + b.x * vw, top: vtop + b.y * vh, width: b.w * vw, height: b.h * vh, borderRadius: 24,
          backdropFilter: 'blur(38px)', WebkitBackdropFilter: 'blur(38px)', background: 'rgba(90,70,100,0.35)'}} />
      ))}
    </div>
  );
};

const groups = (words: Word[], most = 99) => {   // 1 to 4 words per caption, broken at pauses and punctuation; most: letters on one line
  const out: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    if (cur.length >= 4 || !next || cur.concat(next).reduce((a, x) => a + x.w.length + 1, 0) > most || next.start - w.end > 0.35 || /[.!?,]$/.test(w.w)) {
      out.push(cur);
      cur = [];
    }
  });
  return out;
};

// the part of the frame that is the game, cut to a W x H window (streamers' layouts add chat boxes, bars and borders around it);
// centered, but slid off a facecam sitting on the game
export const gameRegion = (s: Seg, W: number, H: number): Box => {
  const cam = s.facecam && s.facecam.w > 0.05 ? s.facecam : null;
  const gb: Box = s.gamebox && s.gamebox.w > 0.2 && s.gamebox.h > 0.2 ? s.gamebox : {x: 0, y: 0, w: 1, h: 1};
  const gw = Math.min(gb.w, (gb.h * s.srcH * (W / H)) / s.srcW);
  let gx = gb.x + (gb.w - gw) / 2;
  const camOnGame = cam && cam.y < gb.y + gb.h && cam.y + cam.h > gb.y;
  if (camOnGame && cam.x + cam.w / 2 > 0.5 && gx + gw > cam.x) gx = Math.max(gb.x, cam.x - gw);
  if (camOnGame && cam.x + cam.w / 2 <= 0.5 && gx < cam.x + cam.w) gx = Math.min(gb.x + gb.w - gw, cam.x + cam.w);
  return {x: gx, y: gb.y, w: gw, h: gb.h};
};

// one segment, laid out (t = seconds into the segment): the game fills the screen, the streamer's face is a small square
const SQ = 330, SQX = 40, SQY = 240;
const square = (c: Box, s: Seg): Box => {          // the facecam cut to a square, centered on it
  const side = Math.min(c.w * s.srcW, c.h * s.srcH);
  const cx = c.x + c.w / 2, cy = c.y + c.h / 2;
  return {x: cx - side / 2 / s.srcW, y: cy - side / 2 / s.srcH, w: side / s.srcW, h: side / s.srcH};
};
// the zoom layout: the game at 1.15x (only the sides trimmed) in a full-width band from y=640, the facecam 16:9 on top,
// a blurred copy of the game behind everything. The hook, setup and captions sit in the blur under the band.
export const ZOOM = 1.3, BAND_Y = 620, BAND_MAX = 860;   // Dec 20: taller band (was 1.15x from y=640)
export const zoomBand = (s: Seg): {r: Box; h: number} => {
  const gb: Box = s.gamebox && s.gamebox.w > 0.2 && s.gamebox.h > 0.2 ? s.gamebox : {x: 0, y: 0, w: 1, h: 1};
  const gw = gb.w / ZOOM;
  const gx = gb.x + (gb.w - gw) / 2;                                       // always centered: the same amount trimmed off each side
  const h = Math.min(BAND_MAX, Math.round((1080 * gb.h * s.srcH) / (gw * s.srcW)));
  return {r: {x: gx, y: gb.y, w: gw, h: gb.h}, h};
};
const ZoomShot: React.FC<{s: Seg; t: number; zoom: number}> = ({s, t, zoom}) => {
  const cam = s.face !== false && s.facecam && s.facecam.w > 0.05 ? s.facecam : null;
  const band = zoomBand(s);
  const FW = 640, FH = 360;
  return (
    <>
      {s.bg ? <Win s={{...s, src: s.bg, srcW: 360, srcH: 640, blurs: []}} r={{x: 0, y: 0, w: 1, h: 1}} W={1080} H={1920} top={0} muted />
        : <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 40%, #3a1458, #0d0718 70%)'}} />}
      {cam && (
        <div style={{position: 'absolute', left: (1080 - FW) / 2, top: 190, width: FW, height: FH, borderRadius: 28, overflow: 'hidden', border: '5px solid #FF4FA0',
          boxShadow: '0 20px 50px rgba(0,0,0,0.6)'}}>
          <Win s={s} r={cam} W={FW - 10} H={FH - 10} top={0} muted t={t} />
        </div>
      )}
      <div style={{position: 'absolute', left: 0, top: BAND_Y, width: 1080, height: band.h, overflow: 'hidden', boxShadow: '0 0 60px rgba(0,0,0,0.65)'}}>
        <Win s={cam ? {...s, blurs: [...(s.blurs ?? []), {t0: -1, t1: 1e6, ...cam}]} : s} r={band.r} W={1080} H={band.h} top={0} zoom={zoom} t={t} />{/* the stream's own webcam, blurred out of the game (it's shown above) */}
      </div>
      <div style={{position: 'absolute', top: BAND_Y - 52, left: 40}}>
        <Credit text={s.credit} />
      </div>
    </>
  );
};
// where the hook, the setup line and the captions go: over the game (crop) or in the blur under the band (zoom)
export const textSpots = (s?: Seg) => {
  if (s?.layout !== 'zoom') return {hook: 660, setup: 820, cap: 1420};
  const b = BAND_Y + zoomBand(s).h;
  return {hook: b + 40, setup: b + 170, cap: Math.min(1640, b + 60)};
};

// ---------- W2 (approved Dec 25): the Miami night, the wordmark under the phone's search bar, the game big, the face in a card,
// captions on the game, credit right under it (the game's own subtitles sit at the bottom). Nothing under y=1540 (the app's own text) or in the outer 60 px (cut off on tall phones).
const GAME_Y = 430, GAME_H = 1000, CARD = 340, CARD_X = 84, CARD_Y = 470;
const Wordmark: React.FC<{text: string; y: number; size: number; w: number}> = ({text, y, size, w}) => (
  <>
    {VICE.stripes.map((c, i) => <div key={c} style={{position: 'absolute', left: 540 - w / 2, top: y + 12 + i * 15, width: w, height: 10, borderRadius: 5, background: c}} />)}
    <div style={{position: 'absolute', left: 0, width: 1080, top: y - size * 0.72, textAlign: 'center', fontFamily: VICE.brush, fontSize: size, lineHeight: 1.3, color: '#fff', whiteSpace: 'nowrap',
      WebkitTextStroke: '2px #fff', textShadow: `7px 7px 0 ${VICE.shade}`}}>{text}</div>
  </>
);
let ruler: CanvasRenderingContext2D | null = null;
const fit = (words: string[]) => {          // one line, always: it shrinks until it fits between the edge and the app's buttons
  ruler = ruler ?? document.createElement('canvas').getContext('2d');
  for (let size = 66; size > 34; size -= 2) {
    ruler!.font = `800 ${size}px Inter`;
    if (words.reduce((a, w) => a + ruler!.measureText(w).width, 0) + 20 * (words.length - 1) <= 800) return size;
  }
  return 34;
};
const W2Shot: React.FC<{s: Seg; t: number; zoom: number; cap?: Word[]}> = ({s, t, zoom, cap}) => {
  const said = cap?.map((w) => w.w.toUpperCase()) ?? [];
  const size = said.length ? fit(said) : 66;
  return (
    <>
      <Img src={staticFile('neo/miami.jpg')} style={{position: 'absolute', width: 1080, height: 1920, objectFit: 'cover'}} />
      <Wordmark text="Grand Theft Auto 6" y={335} size={90} w={700} />
      <div style={{position: 'absolute', left: 0, top: GAME_Y, width: 1080, height: GAME_H, overflow: 'hidden'}}>
        <Win s={s} r={s.view ?? gameRegion(s, 1080, GAME_H)} W={1080} H={GAME_H} top={0} zoom={zoom} t={t} />
      </div>
      {VICE.stripes.map((c, i) => <div key={c} style={{position: 'absolute', left: 0, top: GAME_Y + GAME_H + i * 8, width: 1080, height: 8, background: c}} />)}
      {s.card && (
        <div style={{position: 'absolute', left: CARD_X, top: CARD_Y, width: CARD, height: CARD, borderRadius: 30, overflow: 'hidden', boxShadow: '0 0 0 7px #fff, 0 12px 44px rgba(0,0,0,.7)'}}>
          <Win s={s} r={s.card} W={CARD} H={CARD} top={0} muted t={t} />
        </div>
      )}
      <div style={{position: 'absolute', left: CARD_X, top: 1472, display: 'flex', alignItems: 'center', gap: 12, height: 54, padding: '0 24px 0 20px', borderRadius: 27, background: '#14081e',
        fontFamily: 'Inter', fontWeight: 600, fontSize: 26, color: '#fff', whiteSpace: 'nowrap'}}>
        <span style={{width: 16, height: 16, borderRadius: 8, background: '#9146ff'}} />{s.credit.replace(/^🎥\s*/, '')}</div>
      {cap && (
        <div style={{position: 'absolute', left: 0, width: 1080, top: 1225, display: 'flex', justifyContent: 'center', gap: 20, fontFamily: 'Inter', fontWeight: 800, fontSize: size, lineHeight: 1.25, whiteSpace: 'nowrap'}}>
          {cap.map((w, i) => {
            const now = t >= w.start - 0.03 && t <= w.end + 0.08;
            return (
              <span key={i} style={{position: 'relative', color: '#fff', WebkitTextStroke: now ? undefined : '12px #14051e', paintOrder: 'stroke fill'}}>
                {now && <span style={{position: 'absolute', left: -12, right: -12, top: -4, bottom: -4, borderRadius: 14, background: VICE.stripes[2]}} />}
                <span style={{position: 'relative'}}>{said[i]}</span>
              </span>
            );
          })}
        </div>
      )}
    </>
  );
};

export const Shot: React.FC<{s: Seg; t: number; camY?: number}> = ({s, t, camY = SQY}) => {
  const cam = s.face !== false && s.facecam && s.facecam.w > 0.05 ? s.facecam : null;
  const game = gameRegion(s, 1080, 1920);
  // punch-in on the peak: up to 10% over 0.35 s, held, then eased back
  const pk = s.peak ?? -9;
  const zoom = 1 + 0.1 * clamp01((t - (pk - 0.35)) / 0.35) * clamp01((pk + 1.4 - t) / 0.4);
  const caps = groups(s.words ?? [], s.layout === 'w2' ? 21 : 99);
  const cap = caps.find((g) => t >= g[0].start - 0.05 && t <= g[g.length - 1].end + 0.25);
  const zl = s.layout === 'zoom';
  if (s.layout === 'w2') {
    return (
      <AbsoluteFill style={{background: '#0d0718'}}>
        <W2Shot s={s} t={t} zoom={zoom} cap={cap} />
        {s.flash && <AbsoluteFill style={{background: '#fff', opacity: clamp01(1 - (s.dur - t) / 0.12) * 0.9}} />}
      </AbsoluteFill>
    );
  }
  const spots = textSpots(s);
  return (
    <AbsoluteFill style={{background: '#0d0718'}}>
      {zl ? <ZoomShot s={s} t={t} zoom={zoom} /> : <Win s={s} r={game} W={1080} H={1920} top={0} zoom={zoom} t={t} />}
      {!zl && cam && (
        <div style={{position: 'absolute', left: SQX, top: camY, width: SQ, height: SQ, borderRadius: 28, overflow: 'hidden', padding: 5, boxSizing: 'border-box',
          background: `linear-gradient(135deg, ${NEO.pink}, ${NEO.cyan})`, boxShadow: '0 14px 34px rgba(0,0,0,0.6), 0 0 28px rgba(255,79,168,.45)'}}>
          <div style={{position: 'relative', width: SQ - 10, height: SQ - 10, borderRadius: 23, overflow: 'hidden'}}><Win s={s} r={square(cam, s)} W={SQ - 10} H={SQ - 10} top={0} muted t={t} /></div>
        </div>
      )}
      {!zl && <div style={{position: 'absolute', top: cam ? camY + SQ + 14 : camY, left: SQX}}>
        <Credit text={s.credit} />
      </div>}
      {s.label && (
        <div style={{position: 'absolute', left: 0, right: 0, top: 700, textAlign: 'center'}}>
          <span style={{display: 'inline-block', fontFamily: MONT, fontWeight: 900, fontSize: 40, letterSpacing: 2, padding: '8px 24px', borderRadius: 999, color: '#fff',
            background: 'linear-gradient(90deg, #ff4fa8, #ff7a6a)', boxShadow: '0 0 26px rgba(255,79,168,.6)',
            transform: `scale(${outBack(clamp01(t / 0.3), 2)})`}}>{s.label}</span>
        </div>
      )}
      {cap && (
        <div style={{position: 'absolute', left: 40, right: 40, top: spots.cap, textAlign: 'center'}}>
          <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 56, lineHeight: 1.35, color: '#fff'}}>
            {cap.map((w, i) => {
              const now = t >= w.start - 0.03 && t <= w.end + 0.08;
              return <span key={i} style={{margin: '0 4px', padding: '0 10px', borderRadius: 12, color: now ? '#14051f' : '#fff', background: now ? NEO.pink : 'transparent',
                boxShadow: now ? '0 0 22px rgba(255,79,168,.7)' : 'none', textShadow: now ? 'none' : '0 4px 0 #12021f, 0 0 16px rgba(0,0,0,.9), 0 0 4px #000'}}>{w.w}</span>;
            })}
          </span>
        </div>
      )}
      {s.flash && <AbsoluteFill style={{background: '#fff', opacity: clamp01(1 - (s.dur - t) / 0.12) * 0.9}} />}
    </AbsoluteFill>
  );
};

// the hook: a small headline over the game for the first 3 s, then gone
const Hook: React.FC<{text: string; t: number; top?: number}> = ({text, t, top = 660}) => {
  if (!text || t > 3.3) return null;
  const k = outBack(clamp01(t / 0.35), 1.8) * (1 - clamp01((t - 3.0) / 0.3));
  const up = text.toUpperCase().trim(), cut = up.lastIndexOf(' ');
  return (
    <div style={{position: 'absolute', left: 50, right: 50, top, opacity: clamp01(k * 1.5), transform: `scale(${0.8 + 0.2 * k})`}}>
      <NeoHead parts={[cut > 0 ? up.slice(0, cut + 1) : '', cut > 0 ? up.slice(cut + 1) : up, '']} size={up.length > 22 ? 76 : up.length > 14 ? 88 : 100} />
    </div>
  );
};

// our name, top right: bobs gently, and every 4 s does a little hop with a squash on landing
export const Brand: React.FC<{t: number}> = ({t}) => {
  const ph = t % 4;
  const hop = ph < 0.5 ? Math.sin((ph / 0.5) * Math.PI) * 26 : 0;
  const squash = ph >= 0.5 && ph < 0.68 ? Math.sin(((ph - 0.5) / 0.18) * Math.PI) * 0.1 : 0;
  const bob = Math.sin(t * 2.2) * 4;
  const pop = outBack(clamp01(t / 0.5), 2);
  return (
    <div style={{position: 'absolute', bottom: 70, left: 0, right: 0, display: 'flex', justifyContent: 'center', transformOrigin: '50% 100%',
      transform: `translateY(${-hop + bob}px) scale(${pop * (1 + squash)}, ${pop * (1 - squash)})`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 10, padding: '6px 24px', borderRadius: 999, background: 'rgba(13,7,24,0.78)',
        border: '2px solid #FF4FA0', boxShadow: '0 8px 24px rgba(0,0,0,0.45)'}}>
        <span style={{fontFamily: VICE.brush, fontSize: 40, color: '#FFF3EA', lineHeight: 1.1, whiteSpace: 'nowrap'}}>Vice <span style={{color: '#FFC83C'}}>Stories</span></span>
      </div>
    </div>
  );
};

// the context line: what is going on, so someone scrolling in understands the moment before it lands
// where the facecam strip meets the game (the hook sits just above it, the setup line just below)

const Setup: React.FC<{text: string; t: number; top?: number}> = ({text, t, top = 820}) => {
  const hold = Math.min(3.5, Math.max(2.6, text.split(' ').length / 3.4 + 0.6));
  if (t < 0 || t > hold + 0.3) return null;
  const k = outBack(clamp01(t / 0.3), 1.6) * (1 - clamp01((t - hold) / 0.3));
  return (
    <div style={{position: 'absolute', left: 90, right: 90, top, display: 'flex', justifyContent: 'center', opacity: k}}>
      <span style={{display: 'inline-block', fontFamily: SANS, fontWeight: 700, fontSize: 34, lineHeight: 1.25, padding: '10px 20px', borderRadius: 16,
        background: 'rgba(13,7,24,0.72)', color: '#fff', textAlign: 'center'}}>{text}</span>
    </div>
  );
};

export const EdClip: React.FC<EdClipProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  useEdFonts();
  useNeoFonts();
  const w2 = p.segs[0]?.layout === 'w2';       // the new look carries its own title and no other text
  let at = 0;
  const parts = p.segs.map((s, i) => {
    const from = Math.round(at * fps), len = Math.max(1, Math.round(s.dur * fps));
    at += s.dur;
    const t = (frame - from) / fps;
    return (
      <Sequence key={i} from={from} durationInFrames={len}>
        <Shot s={s} t={t} />
        {i > 0 && <Audio src={staticFile('sfx/whoosh.mp3')} volume={0.35} endAt={Math.round(0.6 * fps)} />}
        {s.peak != null && s.peak > 0.2 && (
          <Sequence from={Math.round((s.peak - 0.05) * fps)} durationInFrames={Math.round(1.2 * fps)}>
            <Audio src={staticFile('sfx/impact.mp3')} volume={0.3} />
          </Sequence>
        )}
      </Sequence>
    );
  });
  return (
    <AbsoluteFill style={{background: '#0d0718'}}>
      {parts}
      {!w2 && <Hook text={p.hook} t={frame / fps} top={textSpots(p.segs[0]).hook} />}
      {!w2 && p.setup && <Setup text={p.setup} t={frame / fps - (p.setupAt ?? 0)} top={textSpots(p.segs[p.segs.length - 1]).setup} />}
      {!w2 && <GtaMark />}
      {!w2 && <Brand t={frame / fps} />}
      {p.follow && <LogoOutro t={frame / fps} at={p.follow.at} />}
    </AbsoluteFill>
  );
};

// Dec 19: GRAND THEFT AUTO 6 written on every clip, top center, in the game's sunset colours
const GtaMark: React.FC = () => (
  <div style={{position: 'absolute', left: 0, right: 0, top: 46, textAlign: 'center', zIndex: 20}}>
    <span style={{fontFamily: 'Anton', fontSize: 66, letterSpacing: 3, lineHeight: 1.25, padding: '6px 4px', display: 'inline-block', background: 'linear-gradient(90deg, #ff4fa8, #ff9a5a 55%, #ffd36a)',
      WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 4px 0 #12021f) drop-shadow(0 0 18px rgba(0,0,0,.8))'}}>GRAND THEFT AUTO 6</span>
  </div>
);

// ---------- GTA 5 vs GTA 6: the same action in both games, GTA 5 on top, GTA 6 below, playing together ----------
export type Pair = {top: Seg; bottom: Seg; dur: number; action: string};
export type EdVsProps = {pairs: Pair[]; hook: string; badge: string; duration: number; follow?: Follow};

const Half: React.FC<{s: Seg; top: number; label: string; tone: string; t: number; volume: number}> = ({s, top, label, tone, t, volume}) => {
  const H = 960;
  const r = gameRegion(s, 1080, H);
  const pk = s.peak ?? -9;
  const zoom = 1 + 0.08 * clamp01((t - (pk - 0.3)) / 0.3) * clamp01((pk + 1.2 - t) / 0.4);
  const k = Math.max(1080 / (r.w * s.srcW), H / (r.h * s.srcH)) * zoom;
  const vw = s.srcW * k, vh = s.srcH * k;
  return (
    <div style={{position: 'absolute', left: 0, top, width: 1080, height: H, overflow: 'hidden'}}>
      <OffthreadVideo src={staticFile(s.src)} volume={volume} startFrom={Math.round(s.from * FPS)}
        style={{position: 'absolute', left: -r.x * vw + (1080 - r.w * vw) / 2, top: -r.y * vh + (H - r.h * vh) / 2, width: vw, height: vh}} />
      <div style={{position: 'absolute', left: 60, top: top === 0 ? 240 : 40, transform: `scale(${outBack(clamp01(t / 0.3), 2)})`, transformOrigin: 'left center'}}>
        <span style={{display: 'inline-block', fontFamily: SANS, fontWeight: 900, fontSize: 64, padding: '6px 24px', borderRadius: 18, background: tone, color: '#fff',
          boxShadow: '0 10px 30px rgba(0,0,0,0.5)'}}>{label}</span>
      </div>
      <div style={{position: 'absolute', left: 40, top: top === 0 ? 386 : 136}}>
        <Credit text={s.credit} size={23} />
      </div>
    </div>
  );
};

export const EdVs: React.FC<EdVsProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  useEdFonts();
  useNeoFonts();
  let at = 0;
  const parts = p.pairs.map((pr, i) => {
    const from = Math.round(at * fps), len = Math.max(1, Math.round(pr.dur * fps));
    at += pr.dur;
    const t = (frame - from) / fps;
    const pop = outBack(clamp01(t / 0.35), 1.8);
    return (
      <Sequence key={i} from={from} durationInFrames={len}>
        <AbsoluteFill style={{background: '#0d0718'}}>
          <Half s={pr.top} top={0} label="GTA 5" tone="#5b5f6b" t={t} volume={0.3} />
          <Half s={pr.bottom} top={960} label="GTA 6" tone="#FF4FA0" t={t} volume={1} />
          <div style={{position: 'absolute', left: 0, right: 0, top: 957, height: 6, background: '#FF4FA0'}} />
          <div style={{position: 'absolute', left: 40, right: 40, top: 890, textAlign: 'center', transform: `scale(${0.7 + 0.3 * pop})`}}>
            <span style={{display: 'inline-block', fontFamily: SANS, fontWeight: 900, fontSize: 84, lineHeight: 1.05, color: '#FFE07A', textTransform: 'uppercase',
              WebkitTextStroke: '10px #1a0a2e', paintOrder: 'stroke fill', textShadow: '0 8px 30px rgba(0,0,0,0.6)'}}>{i === 0 ? p.hook : pr.action}</span>
          </div>
        </AbsoluteFill>
        {i > 0 && <Audio src={staticFile('sfx/whoosh.mp3')} volume={0.35} endAt={Math.round(0.6 * fps)} />}
        {pr.bottom.peak != null && pr.bottom.peak > 0.2 && (
          <Sequence from={Math.round((pr.bottom.peak - 0.05) * fps)} durationInFrames={Math.round(1.2 * fps)}>
            <Audio src={staticFile('sfx/impact.mp3')} volume={0.3} />
          </Sequence>
        )}
      </Sequence>
    );
  });
  return (
    <AbsoluteFill style={{background: '#0d0718'}}>
      {parts}
      <Brand t={frame / fps} />
      {p.follow && <LogoOutro t={frame / fps} at={p.follow.at} />}
    </AbsoluteFill>
  );
};
