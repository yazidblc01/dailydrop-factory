// ---------- A Vice City Story: one text conversation that tells a story, over muted GTA 6 gameplay (engine/vicestory.py) ----------
// Layout (1080x1920), inside the apps' safe zone (top 270, bottom 1440, right 912 from y 980):
//   the wordmark   the cast in a brush script on sunset stripes (center ~355), "A VICE CITY STORY" under it (~505)
//   the window     an iMessage window, x 168 to 912, from y 575; it grows message by message and clears to a new page
//                  when the next message wouldn't fit above y 1400
//   background     the gameplay, full screen, muted
// Sound: music under it, a sent / received sound per message, a hit on each reveal.
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, clamp01, outBack} from './kit';

export type StoryMsg = {me: boolean; text: string; hit: boolean; at: number};
export type EdViceStoryProps = {top: string; sub: string; contact: string; msgs: StoryMsg[]; bg: string; music?: string | null;
  duration: number; outroAt: number};

const TXT = 'ViceStory Text', BRUSH = 'ViceStory Brush', CAPS = 'ViceStory Caps';
const X0 = 168, X1 = 912, WY = 575, HEAD = 110, PAD_TOP = 22, PAD_BOT = 22, MAXY = 1400;
const FS = 38, LH = 48, BW = 480, GAP_SAME = 10, GAP_SWAP = 16, BPX = 26, BPY = 14;
const BLUE = '#0A84FF', GREY = '#E9E9EB';

const useFonts = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('vice story fonts'));
  useEffect(() => {
    const faces = [new FontFace(TXT, `url(${staticFile('fonts/inter-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace(BRUSH, `url(${staticFile('fonts/kaushan-script-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace(CAPS, `url(${staticFile('fonts/bebas-neue-latin-400-normal.woff2')})`, {weight: '400'})];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => (document.fonts as any).add(f)); setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

type Row = {i: number; page: number; y: number; w: number; h: number; lines: string[]; me: boolean};

// pages and positions, measured once with the real font: a new page when the next message wouldn't fit above MAXY
const layout = (msgs: StoryMsg[]): Row[] => {
  const c = document.createElement('canvas').getContext('2d')!;
  c.font = `400 ${FS}px "${TXT}"`;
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
  let page = 0, y = WY + HEAD + PAD_TOP;
  msgs.forEach((m, i) => {
    const lines = wrap(m.text);
    const w = Math.max(...lines.map((l) => c.measureText(l).width)) + 2 * BPX, h = lines.length * LH + 2 * BPY;
    const prev = rows[rows.length - 1];
    let top = prev && prev.page === page ? y + (prev.me === m.me ? GAP_SAME : GAP_SWAP) : y;
    if (top + h + PAD_BOT > MAXY) { page += 1; top = WY + HEAD + PAD_TOP; }
    rows.push({i, page, y: top, w, h, lines, me: m.me});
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

export const EdViceStory: React.FC<EdViceStoryProps> = (p) => {
  const ready = useFonts();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const rows = useMemo(() => (ready ? layout(p.msgs) : []), [ready, p.msgs]);
  if (!ready) return null;
  const shown = rows.filter((r) => t >= p.msgs[r.i].at);
  const page = shown.length ? shown[shown.length - 1].page : 0;
  const onPage = shown.filter((r) => r.page === page);
  const bottom = onPage.length ? onPage[onPage.length - 1].y + onPage[onPage.length - 1].h + PAD_BOT : WY + HEAD + 70;
  // the window eases to its new height as messages land
  const last = onPage[onPage.length - 1];
  const grow = last ? clamp01((t - p.msgs[last.i].at) / 0.18) : 1;
  const prevBottom = onPage.length > 1 ? onPage[onPage.length - 2].y + onPage[onPage.length - 2].h + PAD_BOT : WY + HEAD + 70;
  const H = (onPage.length > 1 ? prevBottom + (bottom - prevBottom) * grow : bottom) - WY;
  const win = outBack(clamp01((t - 0.15) / 0.4), 1.4);
  const lastHit = Math.max(-9, ...p.msgs.filter((m) => m.hit && m.at <= t).map((m) => m.at));   // a short shake on each reveal
  const shake = t - lastHit < 0.25 ? Math.sin(t * 90) * 6 * (1 - (t - lastHit) / 0.25) : 0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill><OffthreadVideo src={staticFile(p.bg)} muted style={{width: 1080, height: 1920, objectFit: 'cover'}} /></AbsoluteFill>
      <Wordmark top={p.top} sub={p.sub} t={t} />
      <div style={{position: 'absolute', left: X0, top: WY, width: X1 - X0, height: H, borderRadius: 34, background: '#fff', overflow: 'hidden',
        boxShadow: '0 18px 50px rgba(0,0,0,0.45)', transform: `translateX(${shake}px) scale(${0.85 + 0.15 * win})`, opacity: clamp01(win * 1.5), transformOrigin: '50% 0%'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: HEAD, background: '#F6F6F8', borderBottom: '2px solid #DCDCE1'}}>
          <div style={{position: 'absolute', left: 26, top: 16, fontFamily: TXT, fontSize: 64, lineHeight: '64px', color: BLUE}}>‹</div>
          <div style={{position: 'absolute', left: (X1 - X0) / 2 - 26, top: 12, width: 52, height: 52, borderRadius: 26, background: '#A0A5B4',
            color: '#fff', fontFamily: TXT, fontSize: 28, fontWeight: 600, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{p.contact[0]}</div>
          <div style={{position: 'absolute', left: 0, width: '100%', top: 70, textAlign: 'center', fontFamily: TXT, fontSize: 27, color: '#141414'}}>{p.contact} ›</div>
        </div>
        {onPage.map((r) => {
          const a = clamp01((t - p.msgs[r.i].at) / 0.22), k = outBack(a, 1.7);
          return (
            <div key={r.i} style={{position: 'absolute', top: r.y - WY, left: r.me ? X1 - X0 - 34 - r.w : 34, width: r.w, height: r.h, borderRadius: 26,
              background: r.me ? BLUE : GREY, color: r.me ? '#fff' : '#000', fontFamily: TXT, fontSize: FS, lineHeight: `${LH}px`, padding: `${BPY}px ${BPX}px`,
              boxSizing: 'border-box', whiteSpace: 'nowrap', opacity: clamp01(a * 2), transform: `scale(${0.6 + 0.4 * k})`,
              transformOrigin: r.me ? '100% 100%' : '0% 100%'}}>
              {r.lines.map((l, j) => <div key={j}>{l}</div>)}
            </div>
          );
        })}
      </div>
      {p.music && <Audio src={staticFile(p.music)} volume={0.13} />}
      {p.msgs.map((m, i) => (
        <Sequence key={i} from={Math.round(m.at * fps)} durationInFrames={Math.round(1.2 * fps)}>
          <Audio src={staticFile(m.me ? 'sfx/sent.wav' : 'sfx/received.wav')} volume={0.55} />
        </Sequence>
      ))}
      {p.msgs.filter((m) => m.hit).map((m, i) => (
        <Sequence key={`h${i}`} from={Math.round(m.at * fps)} durationInFrames={Math.round(1.5 * fps)}>
          <Audio src={staticFile('sfx/impact.mp3')} volume={0.45} />
        </Sequence>
      ))}
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
