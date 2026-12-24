// ---------- A Vice City Story: one text conversation that tells a story, over muted GTA 6 gameplay (engine/vicestory.py) ----------
// Look (Dec 8 2026, design E): no phone window. Big chat bubbles float straight over the gameplay, the other person's white
// on the left (their name over the first of each run), yours iMessage blue on the right. "•••" typing dots before each
// incoming message. No page clears: when the stack reaches the bottom line the chat scrolls up like a real one, and the old
// bubbles fade out under the wordmark. A soft dark band behind the bubbles and a strong shadow keep them readable on bright clips.
// Layout (1080x1920), inside the apps' safe zone (top 270, bottom 1440, centered on the full width since Dec 9 2026):
//   the wordmark   the cast in a brush script on sunset stripes (center ~355), "A VICE CITY STORY" under it (~505)
//   the bubbles    x 90 to 990 (centered), between y 600 (fade line) and 1400 (bottom line)
//   background     the gameplay, full screen, muted
// Dec 23 2026: a round cartoon contact face (the faces the game's phone uses, video/public/avatars) beside every bubble, theirs on the
// left, yours on the right, sitting on the bubble's bottom line like a real chat. The bubbles move in to make room.
// Sound: music under it, a sent / received sound per message, a hit on each reveal.
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, clamp01, lerp, outBack, outCubic} from './kit';

export type StoryMsg = {me: boolean; text: string; hit: boolean; at: number};
export type EdViceStoryProps = {top: string; sub: string; contact: string; msgs: StoryMsg[]; bg: string; music?: string | null;
  duration: number; outroAt: number; avMe?: string; avThem?: string};

const TXT = 'ViceStory Text', BRUSH = 'ViceStory Brush', CAPS = 'ViceStory Caps';
const AV = 92, AVG = 16, AX = 52;  // the avatar: size, gap to its bubble, distance from the screen edge
const XL = AX + AV + AVG, XR = 1080 - XL, TOP = 610, FADE = 600, MAXY = 1400;
const FS = 44, LH = 56, BW = 680, BPX = 30, BPY = 15, GAP_SAME = 12, GAP_SWAP = 22, NAME = 40;
const BLUE = '#0A84FF';
const TYPE = 0.55;               // the typing dots show up to this long before an incoming message

const useFonts = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('vice story fonts'));
  useEffect(() => {
    const faces = [new FontFace(TXT, `url(${staticFile('fonts/inter-latin-600-normal.woff2')})`, {weight: '600'}),
      new FontFace(BRUSH, `url(${staticFile('fonts/kaushan-script-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace(CAPS, `url(${staticFile('fonts/bebas-neue-latin-400-normal.woff2')})`, {weight: '400'})];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => (document.fonts as any).add(f)); setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

type Row = {i: number; y: number; w: number; h: number; lines: string[]; me: boolean; name: boolean};

// one long column, measured once with the real font: y is the bubble's top as if nothing had scrolled
const layout = (msgs: StoryMsg[]): Row[] => {
  const c = document.createElement('canvas').getContext('2d')!;
  c.font = `600 ${FS}px "${TXT}"`;
  const wrap = (s: string) => {
    const out: string[] = [];
    let cur = '';
    for (const w of s.split(/\s+/)) {
      const x = cur ? `${cur} ${w}` : w;
      if (c.measureText(x).width <= BW || !cur) cur = x; else { out.push(cur); cur = w; }
    }
    if (cur) out.push(cur);
    return out;
  };
  const rows: Row[] = [];
  let y = TOP;
  msgs.forEach((m, i) => {
    const lines = wrap(m.text);
    const w = Math.max(...lines.map((l) => c.measureText(l).width)) + 2 * BPX, h = lines.length * LH + 2 * BPY;
    const prev = rows[rows.length - 1];
    const name = !m.me && (!prev || prev.me);
    let top = prev ? y + (prev.me === m.me ? GAP_SAME : GAP_SWAP) : y;
    if (name) top += NAME;
    rows.push({i, y: top, w, h, lines, me: m.me, name});
    y = top + h;
  });
  return rows;
};

const Wordmark: React.FC<{top: string; sub: string; t: number}> = ({top, sub, t}) => {
  const size = useMemo(() => {
    const c = document.createElement('canvas').getContext('2d')!;
    let s = 140;
    for (; s > 70; s -= 4) { c.font = `400 ${s}px "${BRUSH}"`; if (c.measureText(top).width <= 860) break; }
    return s;
  }, [top]);
  const pop = outBack(clamp01(t / 0.45), 1.8), fade = clamp01(t / 0.2);
  const stripes = ['#FFC83C', '#FF7846', '#F03C78'];
  return (
    <div style={{position: 'absolute', left: 0, top: 175, width: 1080, height: 420, opacity: fade, transform: `scale(${0.7 + 0.3 * pop})`, transformOrigin: '540px 190px'}}>
      {stripes.map((col, i) => (
        <div key={i} style={{position: 'absolute', left: 170, top: 215 + i * 22, width: 740, height: 16, borderRadius: 8, background: col,
          transform: `scaleX(${clamp01((t - 0.15 - i * 0.06) / 0.3)})`, transformOrigin: 'left'}} />
      ))}
      <div style={{position: 'absolute', left: 0, width: 1080, top: 180 - size * 0.72, textAlign: 'center', fontFamily: BRUSH, fontSize: size,
        lineHeight: 1.1, color: '#fff', whiteSpace: 'nowrap', textShadow: '9px 9px 0 #3c0a46', WebkitTextStroke: '2px #fff'}}>{top}</div>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 330 - 26, textAlign: 'center', fontFamily: CAPS, fontSize: 44, letterSpacing: 6,
        color: '#fff', textShadow: '0 3px 10px rgba(0,0,0,0.55)'}}>{sub}</div>
    </div>
  );
};

const Avatar: React.FC<{src: string; me: boolean; y: number; o: number; k: number}> = ({src, me, y, o, k}) => (!src ? null :
  <img src={staticFile(src)} style={{position: 'absolute', left: me ? 1080 - AX - AV : AX, top: y - AV, width: AV, height: AV, borderRadius: AV / 2,
    objectFit: 'cover', border: '4px solid #fff', boxSizing: 'border-box', boxShadow: '0 10px 26px rgba(0,0,0,.6)', opacity: o,
    transform: `scale(${0.5 + 0.5 * outBack(k, 1.7)})`, transformOrigin: '50% 100%'}} />
);

export const EdViceStory: React.FC<EdViceStoryProps> = (p) => {
  const ready = useFonts();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const rows = useMemo(() => (ready ? layout(p.msgs) : []), [ready, p.msgs]);
  if (!ready) return null;
  const M = p.msgs;
  // typing dots: from TYPE before an incoming message (never before the previous one has landed)
  const typeFrom = (i: number) => Math.max(i ? M[i - 1].at + 0.3 : 0.2, M[i].at - TYPE);
  const typing = rows.find((r) => !r.me && t >= typeFrom(r.i) && t < M[r.i].at && M[r.i].at - typeFrom(r.i) > 0.2);
  // the scroll: the lowest visible thing sits on the bottom line, eased in 0.25 s after each change
  const need = (r: Row | undefined) => (r ? Math.max(0, r.y + r.h - MAXY) : 0);
  const shownAt = (tt: number) => rows.filter((r) => tt >= M[r.i].at).pop();
  const events = rows.flatMap((r) => (r.me ? [M[r.i].at] : [typeFrom(r.i), M[r.i].at])).filter((e) => e <= t);
  const lastEv = events.length ? Math.max(...events) : 0;
  const target = (tt: number) => {
    const ty = rows.find((r) => !r.me && tt >= typeFrom(r.i) && tt < M[r.i].at);
    return Math.max(need(shownAt(tt)), need(ty));
  };
  const scroll = lerp(target(lastEv - 0.001), target(t), outCubic(clamp01((t - lastEv) / 0.25)));
  const lastHit = Math.max(-9, ...M.filter((m) => m.hit && m.at <= t).map((m) => m.at));   // a short shake on each reveal
  const shake = t - lastHit < 0.25 ? Math.sin(t * 90) * 7 * (1 - (t - lastHit) / 0.25) : 0;
  const shown = rows.filter((r) => t >= M[r.i].at);
  const fadeOf = (y: number) => clamp01((y - (FADE - 70)) / 90);
  const avMe = p.avMe || '', avThem = p.avThem || '';
  const bubble = (r: Row, k: number, hit: boolean) => {
    const y = r.y - scroll;
    const pop = hit ? 1 + 0.18 * Math.max(0, 1 - Math.abs(k - 0.6) / 0.4) : 1;
    return (
      <React.Fragment key={r.i}>
        {r.name && <div style={{position: 'absolute', left: XL + 10, top: y - NAME + 2, fontFamily: TXT, fontWeight: 600, fontSize: 26, color: '#fff',
          textShadow: '0 2px 8px rgba(0,0,0,.9)', opacity: fadeOf(y - NAME) * clamp01(k * 2)}}>{p.contact}</div>}
        <div style={{position: 'absolute', top: y, left: r.me ? XR - r.w : XL, width: r.w, height: r.h, borderRadius: 34,
          background: r.me ? BLUE : '#fff', color: r.me ? '#fff' : '#000', fontFamily: TXT, fontWeight: 600, fontSize: FS, lineHeight: `${LH}px`,
          padding: `${BPY}px ${BPX}px`, boxSizing: 'border-box', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(0,0,0,.6), 0 2px 6px rgba(0,0,0,.4)',
          opacity: clamp01(k * 2) * fadeOf(y), transform: `scale(${(0.6 + 0.4 * outBack(k, 1.7)) * pop})`, transformOrigin: r.me ? '100% 100%' : '0% 100%'}}>
          {r.lines.map((l, j) => <div key={j}>{l}</div>)}
        </div>
        <Avatar src={r.me ? avMe : avThem} me={r.me} y={y + r.h} o={clamp01(k * 2) * fadeOf(y + r.h - AV)} k={k} />
      </React.Fragment>
    );
  };
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill><OffthreadVideo src={staticFile(p.bg)} muted style={{width: 1080, height: 1920, objectFit: 'cover'}} /></AbsoluteFill>
      {/* the dark band behind the bubbles: readable on bright clips, the game still shows */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 520, height: 960,
        background: 'linear-gradient(rgba(0,0,0,0), rgba(0,0,0,.42) 18%, rgba(0,0,0,.42) 82%, rgba(0,0,0,0))'}} />
      <div style={{position: 'absolute', inset: 0, transform: `translateX(${shake}px)`}}>
        {shown.map((r) => bubble(r, clamp01((t - M[r.i].at) / 0.22), M[r.i].hit))}
        {typing && (() => {
          const y = typing.y - scroll, k = clamp01((t - typeFrom(typing.i)) / 0.15);
          return (
            <React.Fragment>
              {typing.name && <div style={{position: 'absolute', left: XL + 10, top: y - NAME + 2, fontFamily: TXT, fontWeight: 600, fontSize: 26, color: '#fff',
                textShadow: '0 2px 8px rgba(0,0,0,.9)', opacity: k}}>{p.contact}</div>}
              <div style={{position: 'absolute', top: y, left: XL, width: 150, height: LH + 2 * BPY, borderRadius: 34, background: '#fff', display: 'flex',
                alignItems: 'center', justifyContent: 'center', gap: 12, boxShadow: '0 12px 34px rgba(0,0,0,.6)', opacity: k, transform: `scale(${0.7 + 0.3 * k})`, transformOrigin: '0% 100%'}}>
                {[0, 1, 2].map((d) => <div key={d} style={{width: 16, height: 16, borderRadius: 8, background: '#8e8e93',
                  opacity: 0.35 + 0.65 * Math.max(0, Math.sin((t * 7) - d * 0.9))}} />)}
              </div>
              <Avatar src={avThem} me={false} y={y + LH + 2 * BPY} o={k} k={k} />
            </React.Fragment>
          );
        })()}
      </div>
      <Wordmark top={p.top} sub={p.sub} t={t} />
      {p.music && <Audio src={staticFile(p.music)} volume={0.13} />}
      {M.map((m, i) => (
        <Sequence key={i} from={Math.round(m.at * fps)} durationInFrames={Math.round(1.2 * fps)}>
          <Audio src={staticFile(m.me ? 'sfx/sent.wav' : 'sfx/received.wav')} volume={0.55} />
        </Sequence>
      ))}
      {M.filter((m) => m.hit).map((m, i) => (
        <Sequence key={`h${i}`} from={Math.round(m.at * fps)} durationInFrames={Math.round(1.5 * fps)}>
          <Audio src={staticFile('sfx/impact.mp3')} volume={0.45} />
        </Sequence>
      ))}
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
