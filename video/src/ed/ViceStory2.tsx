// ---------- A Vice City Story, new look (live from Dec 30 2026) ----------
// The flow: a stacked GTA style question on screen from the very first frame, then a dark iPhone chat that starts small and grows as they
// text, with the channel's logo under it (the chat never touches the app buttons: x 168 to 912, down to y 1342), two voices, a like button that pops up once under the chat,
// sunset stripes that slice across when the story jumps ("Night 2"), and an end card with a question for the viewer.
// Every time is in seconds and comes from engine/story2.py, which lays the voices first.
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {clamp01, lerp, outBack, outCubic, rnd} from './kit';

export type Msg2 = {me: boolean; who?: string; text: string;              // who: only in a group chat
  hit?: boolean; at: number; len: number; scene: number};
export type Cut = {at: number; label: string};
export type EdViceStory2Props = {hook: string[]; cast: string[]; chatAt: number; end: string[]; endAt: number; contact: string; avThem: string; group?: {name: string; src: string}[] | null;
  unread: string; stamps: string[]; msgs: Msg2[]; cuts: Cut[]; likeAt?: number | null; bgs: {src: string; at: number}[]; music?: string | null; voice?: string | null; duration: number};

const TXT = 'VS2 Text', BRUSH = 'VS2 Brush', TITLE = 'VS2 Title';
const L = 168, W = 744, T = 262, HEAD = 158, LINE = 2, FOOT = 104, MAXB = 1342;          // the chat card
const FS = 46, LH = 54, BPX = 28, BPY = 11, GAP = 11, PADX = 26, PADT = 104, PADB = 20, BW = 560, AV = 62, IN = AV + 14, NAME = 36;          // a group chat: the face, the room it takes, the name line
const VIEW = MAXB - T - HEAD - LINE - FOOT;                                            // room for the messages
const PINK = '#F03C78', ORANGE = '#FF7846', YELLOW = '#FFC83C', PURPLE = '#3c0a46', BLUE = '#0A84FF';
export const CUT_IN = 0.24, CUT_HOLD = 0.46, CUT_OUT = 0.24;                    // one stripes transition: 0.94 s

export const useFonts = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('vice story 2 fonts'));
  useEffect(() => {
    Promise.all([new FontFace(TXT, `url(${staticFile('fonts/inter-latin-600-normal.woff2')})`, {weight: '600'}),
      new FontFace(BRUSH, `url(${staticFile('fonts/kaushan-script-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace(TITLE, `url(${staticFile('fonts/ranchers-latin-400-normal.woff2')})`, {weight: '400'})].map((f) => f.load()))
      .then((l) => { l.forEach((f) => (document.fonts as any).add(f)); setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

type Row = {i: number; y: number; w: number; h: number; lines: string[]; tail: boolean; first: boolean};
const layout = (msgs: Msg2[], scene: number, group: boolean): Row[] => {                         // y from the top of the message area, as if nothing scrolled
  const c = document.createElement('canvas').getContext('2d')!;
  c.font = `600 ${FS}px "${TXT}"`;
  const rows: Row[] = [];
  let y = PADT;
  msgs.forEach((m, i) => {
    if (m.scene !== scene) return;
    const lines: string[] = [], pv = msgs[i - 1], other = (n?: Msg2) => !n || n.scene !== scene || n.me !== m.me || n.who !== m.who;
    const first = group && !m.me && other(pv), room = group && !m.me ? BW - IN + 20 : BW;
    if (first) y += NAME;
    let cur = '';
    for (const w of m.text.split(/\s+/)) {
      const x = cur ? `${cur} ${w}` : w;
      if (!cur || c.measureText(x).width <= room) cur = x; else { lines.push(cur); cur = w; }
    }
    lines.push(cur);
    const h = lines.length * LH + 2 * BPY, nx = msgs[i + 1];
    rows.push({i, y, h, lines, w: Math.max(...lines.map((l) => c.measureText(l).width)) + 2 * BPX, tail: other(nx), first});
    y += h + GAP;
  });
  return rows;
};

// the stacked title: tall tight letters, every line inside one fat black outline
export const Title: React.FC<{lines: string[]; top: number; box: [number, number]; k: number; cx?: number}> = ({lines, top, box, k, cx = 540}) => {
  const {fs, step} = useMemo(() => {
    const c = document.createElement('canvas').getContext('2d')!;
    c.font = `400 200px "${TITLE}"`;
    const w = Math.max(...lines.map((l) => c.measureText(l).width)) / 200, st = 0.86 * 1.12;
    const f = Math.min(box[0] / w, box[1] / (st * lines.length));
    return {fs: f, step: f * st};
  }, [lines.join('|'), box[0], box[1]]);
  const layer = (dy: number, sw: number) => lines.map((l, i) => (
    <text key={i} transform={`translate(${cx} ${top + dy + step * (i + 0.82)}) scale(1 1.12)`} textAnchor="middle" fontSize={fs} fontFamily={TITLE}
      fill={sw ? '#000' : '#fff'} stroke={sw ? '#000' : 'none'} strokeWidth={sw} strokeLinejoin="round">{l}</text>
  ));
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, overflow: 'visible', transform: `scale(${k})`, transformOrigin: `${cx}px ${top + step * lines.length / 2}px`}}>
      {layer(Math.min(9, fs * 0.05), Math.min(42, fs * 0.25))}{layer(0, Math.min(40, fs * 0.24))}{layer(0, 0)}
    </svg>
  );
};

export const Face: React.FC<{src: string; x: number; y: number; z: number; k: number}> = ({src, x, y, z, k}) => (
  <img src={staticFile(src)} style={{position: 'absolute', left: x, top: y, width: z, height: z, borderRadius: z / 2, objectFit: 'cover', border: '12px solid #fff',
    boxSizing: 'border-box', boxShadow: '0 20px 60px rgba(0,0,0,.6)', transform: `scale(${k})`}} />
);

// the channel's name on its sunset stripes: on screen the whole time (big at the start, small under the chat, biggest at the end)
export const Logo: React.FC<{size: number; y: number; o?: number; k?: number}> = ({size, y, o = 1, k = 1}) => (
  <div style={{position: 'absolute', left: 0, top: y, width: 1080, opacity: o, transform: `scale(${k})`}}>
    {[YELLOW, ORANGE, PINK].map((c, i) => <div key={c} style={{position: 'absolute', left: 540 - size * 2.6, top: size * (1.06 + i * 0.13), width: size * 5.2, height: size * 0.095, borderRadius: 9, background: c, boxShadow: '0 2px 8px rgba(0,0,0,.35)'}} />)}
    <div style={{position: 'relative', textAlign: 'center', fontFamily: BRUSH, fontSize: size, lineHeight: 1.2, color: '#fff', whiteSpace: 'nowrap', textShadow: `${size * 0.06}px ${size * 0.06}px 0 ${PURPLE}, 0 4px 18px rgba(0,0,0,.5)`}}>Vice Stories</div>
  </div>
);

export const Header: React.FC<{t: string; w: number; y: number; k: number}> = ({t, w, y, k}) => (       // the show's name, where the video's own header is
  <div style={{position: 'absolute', left: 0, top: y, width: 1080, transform: `scale(${k})`}}>
    {[YELLOW, ORANGE, PINK].map((c, i) => <div key={c} style={{position: 'absolute', left: 540 - w / 2, top: 74 + i * 12, width: w, height: 9, borderRadius: 5, background: c}} />)}
    <div style={{position: 'relative', textAlign: 'center', fontFamily: BRUSH, fontSize: 92, lineHeight: 1.2, color: '#fff', whiteSpace: 'nowrap', textShadow: '6px 6px 0 #3c0a46'}}>{t}</div>
  </div>
);

// everyone in the conversation, side by side (2 rows from 4 people up), clear of the app buttons
const Cast: React.FC<{cast: string[]; mid: number; k: (i: number) => number}> = ({cast, mid, k}) => {
  const n = cast.length, per = n > 3 ? Math.ceil(n / 2) : n, z = n === 1 ? 390 : n === 2 ? 340 : n === 3 ? 240 : 214, gap = n === 2 ? 30 : n === 3 ? 12 : 18;
  const rows = Math.ceil(n / per);
  return <>{cast.map((src, i) => {
    const r = Math.floor(i / per), inRow = r === rows - 1 ? n - per * r : per, w = inRow * z + (inRow - 1) * gap;
    return <Face key={src} src={src} z={z} k={k(i)} x={540 - w / 2 + (i - r * per) * (z + gap)} y={mid - (rows * z + (rows - 1) * gap) / 2 + r * (z + gap)} />;
  })}</>;
};

export const Dim: React.FC<{o: number}> = ({o}) => <AbsoluteFill style={{opacity: o, background: 'linear-gradient(rgba(30,5,40,.35), rgba(30,5,40,.7))'}} />;

export const Stripes: React.FC<{t: number; cut: Cut; times?: [number, number, number]}> = ({t, cut, times}) => {
  const [CUT_IN, CUT_HOLD, CUT_OUT] = times || [0.24, 0.46, 0.24];
  const s = t - cut.at;
  if (s < 0 || s > CUT_IN + CUT_HOLD + CUT_OUT) return null;
  const BAND = 105, SLAB = 1760, ALL = SLAB + 6 * BAND, mid = 540 - ALL / 2, far = ALL / 2 + 540 + 260;    // slanted slab: purple with the 3 bands on both edges
  const kin = outCubic(clamp01(s / CUT_IN)), out = clamp01((s - CUT_IN - CUT_HOLD) / CUT_OUT);
  const x = mid - far * (1 - kin) + far * out * out;
  const pop = outBack(clamp01((s - CUT_IN * 0.7) / 0.22), 1.8), cols = [YELLOW, ORANGE, PINK, PURPLE, PINK, ORANGE, YELLOW];
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: x, top: 0, width: ALL, height: 1920, display: 'flex', transform: 'skewX(-14deg)'}}>
        {cols.map((c, i) => <div key={i} style={{width: i === 3 ? SLAB + 2 : BAND + 1, marginRight: -1, height: 1920, background: c, flexShrink: 0}} />)}
      </div>
      <div style={{position: 'absolute', left: 0, top: 790 + Math.max(0, 210 - 1900 / Math.max(1, cut.label.length)) / 2, width: 1080, textAlign: 'center', fontFamily: BRUSH, fontSize: Math.min(210, 1900 / Math.max(1, cut.label.length)), lineHeight: 1.1, color: '#fff', whiteSpace: 'nowrap',
        textShadow: '12px 12px 0 #14041c', transform: `translateX(${1500 * out * out}px) rotate(-8deg) scale(${pop})`, opacity: pop > 0 ? 1 : 0}}>{cut.label}</div>
    </AbsoluteFill>
  );
};

export const Like: React.FC<{s: number; y: number; x?: number}> = ({s, y, x = 390}) => {                    // pops up, gets tapped at 0.75 s, throws hearts, leaves at 2 s
  if (s < 0 || s > 2.2) return null;
  const k = outBack(clamp01(s / 0.28), 2) * (1 - clamp01((s - 2) / 0.18)), done = s >= 0.75;
  const tap = 1 - 0.16 * Math.max(0, 1 - Math.abs(s - 0.75) / 0.12);
  return (
    <div style={{position: 'absolute', left: x, top: y, width: 300, height: 96, transform: `rotate(-3deg) scale(${k * tap})`}}>
      {done && [0, 1, 2, 3, 4, 5, 6].map((i) => {
        const a = clamp01((s - 0.75) / 0.9), side = i % 2 ? 1 : -1, dx = side * (150 + 130 * rnd(i, 1)) * outCubic(a), dy = -20 - 60 * rnd(i, 2) * a + 90 * a * a;
        return <span key={i} style={{position: 'absolute', left: 128 + dx, top: 24 + dy, fontSize: 32 + 20 * rnd(i, 3), opacity: a < 1 ? 1 - a * a : 0}}>❤️</span>;
      })}
      <div style={{position: 'absolute', inset: 0, borderRadius: 50, background: done ? PINK : '#1c1c1e', border: '5px solid #fff', boxSizing: 'border-box', display: 'flex',
        alignItems: 'center', justifyContent: 'center', gap: 16, color: '#fff', fontFamily: TXT, fontWeight: 600, fontSize: 44, boxShadow: '0 16px 44px rgba(0,0,0,.6)'}}>
        <svg width={54} height={54} viewBox="0 0 24 24" fill="#fff"><path d="M2 10h4v11H2zM8 21h9.5c1 0 1.900-.6 2.200-1.600l2-6.400c.4-1.500-.6-3-2.200-3H14l1-4.500C15.300 3.800 14.200 2.500 13 2.500L8 9.500z" /></svg>
        {done ? 'Liked!' : 'Like'}
      </div>
    </div>
  );
};

const Wave: React.FC<{t: number}> = ({t}) => (
  <div style={{display: 'flex', gap: 6, alignItems: 'center', height: 40}}>
    {[0, 1, 2, 3, 4].map((i) => <i key={i} style={{width: 7, borderRadius: 4, background: PINK, height: 10 + 26 * Math.abs(Math.sin(t * 11 + i * 1.7))}} />)}
  </div>
);

export const EdViceStory2: React.FC<EdViceStory2Props> = (p) => {
  const ready = useFonts();
  const {fps} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const scenes = useMemo(() => (ready ? [...new Set(p.msgs.map((m) => m.scene))].map((s) => layout(p.msgs, s, !!p.group)) : []), [ready, p.msgs]);
  if (!ready) return null;
  const M = p.msgs, swap = CUT_IN + CUT_HOLD / 2;                                // the picture changes while the purple covers it
  const scene = p.cuts.filter((c) => t >= c.at + swap).length;
  const rows = scenes[scene] || [], shown = rows.filter((r) => t >= M[r.i].at);
  const height = (tt: number) => { const l = rows.filter((r) => tt >= M[r.i].at).pop(); return l ? l.y + l.h + PADB : 0; };
  const last = shown[shown.length - 1], since = last ? t - M[last.i].at : 9;
  const H = last ? lerp(height(M[last.i].at - 0.001), height(t), outCubic(clamp01(since / 0.2))) : 0;      // the card grows, then scrolls
  const body = Math.min(H, VIEW), scroll = Math.max(0, H - VIEW), bottom = T + HEAD + LINE + body + FOOT;
  const hitAt = Math.max(-9, ...M.filter((m) => m.hit && m.at <= t).map((m) => m.at)), hs = t - hitAt;
  const shake = hs < 0.28 ? Math.sin(t * 95) * 9 * (1 - hs / 0.28) : 0, zoom = hs < 0.35 ? 1 + 0.035 * (1 - hs / 0.35) : 1;
  const ending = t >= p.endAt, es = t - p.endAt;
  const chatK = outBack(clamp01((t - p.chatAt) / 0.28), 1.5), hookOut = clamp01((t - p.chatAt + 0.12) / 0.16);
  const bgI = Math.max(0, p.bgs.filter((b) => t >= b.at).length - 1), bg = p.bgs[bgI];
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {p.bgs.map((b, i) => (i === bgI ? (
        <Sequence key={i} from={Math.round(b.at * fps)}>
          <AbsoluteFill style={{transform: `scale(${zoom})`}}><OffthreadVideo src={staticFile(bg.src)} muted style={{width: 1080, height: 1920, objectFit: 'cover'}} /></AbsoluteFill>
        </Sequence>) : null))}

      {hookOut < 1 && (
        <AbsoluteFill>
          <Dim o={1 - hookOut} />
          <AbsoluteFill style={{transform: `translateY(${-1300 * hookOut * hookOut}px)`}}>
            <Header t="Grand Theft Auto 6" w={790} y={262} k={1} />
            <Title lines={p.hook} top={p.cast.length > 3 ? 422 : 428} box={[800, p.cast.length > 3 ? 390 : 480]} k={1 + 0.05 * (1 - outCubic(clamp01(t / 0.22))) + 0.02 * t} />
            <Cast cast={p.cast} mid={p.cast.length > 3 ? 1115 : 1150} k={(i) => 0.85 + 0.15 * outBack(clamp01((t - i * 0.06) / 0.3), 2.2)} />
          </AbsoluteFill>
        </AbsoluteFill>
      )}

      {t >= p.chatAt && !ending && (
        <AbsoluteFill style={{transform: `translateX(${shake}px) scale(${zoom})`, transformOrigin: '50% 262px'}}>
          <div style={{position: 'absolute', left: L, top: T, width: W, height: HEAD + LINE + body + FOOT, borderRadius: 44, overflow: 'hidden', background: '#000',
            boxShadow: '0 24px 70px rgba(0,0,0,.6)', transform: `scale(${0.7 + 0.3 * chatK})`, opacity: clamp01((t - p.chatAt) / 0.1), transformOrigin: '50% 0%'}}>
            <div style={{height: HEAD, background: '#1c1c1e', position: 'relative', textAlign: 'center', color: '#fff', fontFamily: TXT, fontWeight: 600}}>
              <div style={{position: 'absolute', left: 24, top: 48, display: 'flex', alignItems: 'center', gap: 8}}>
                <svg width={26} height={44} fill="none" stroke={BLUE} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round"><path d="M21 5 5 22 21 39" /></svg>
                <span style={{background: BLUE, borderRadius: 30, minWidth: 44, height: 44, lineHeight: '44px', textAlign: 'center', padding: '0 12px', boxSizing: 'border-box', fontSize: 28}}>{p.unread}</span>
              </div>
              {p.group ? (
                <div style={{position: 'relative', height: 92, marginTop: 12}}>
                  {p.group.map((g, i) => { const n = p.group!.length, z = n > 2 ? 78 : 84, st = 58; return (
                    <img key={g.name} src={staticFile(g.src)} style={{position: 'absolute', width: z, height: z, borderRadius: z / 2, objectFit: 'cover', border: '4px solid #1c1c1e', boxSizing: 'border-box',
                      left: W / 2 - (z + (n - 1) * st) / 2 + i * st, top: 6, zIndex: n - i}} />); })}
                </div>
              ) : <img src={staticFile(p.avThem)} style={{width: 92, height: 92, borderRadius: 46, marginTop: 12, objectFit: 'cover'}} />}
              <div style={{fontSize: 28, lineHeight: '36px', marginTop: 2}}>{p.contact} <span style={{color: '#8e8e93'}}>›</span></div>
              <svg width={74} height={46} fill="none" stroke={BLUE} strokeWidth={6} strokeLinejoin="round" style={{position: 'absolute', right: 26, top: 52}}>
                <rect x={3} y={3} width={48} height={40} rx={10} /><path d="M51 19 70 7v32L51 27" /></svg>
            </div>
            <div style={{height: LINE, background: '#38383a'}} />
            <div style={{position: 'relative', height: body, overflow: 'hidden'}}>
              <div style={{position: 'absolute', top: 22 - scroll, left: 0, width: W, textAlign: 'center', color: '#8e8e93', fontFamily: TXT, fontWeight: 600, fontSize: 25, lineHeight: '33px'}}>
                iMessage<br />{p.stamps[scene] || ''}</div>
              {shown.map((r) => {
                const m = M[r.i], k = clamp01((t - m.at) / 0.2), y = r.y - scroll, talking = p.voice && t < m.at + m.len;
                const x0 = PADX + (p.group && !m.me ? IN : 0), face = p.group && !m.me && p.group.find((g) => g.name === m.who);
                const lastOf = !shown.some((q) => q.i > r.i && M[q.i].who === m.who && M[q.i].me === m.me && shown.every((z) => z.i <= r.i || z.i >= q.i || M[z.i].who === m.who));
                const wave: React.CSSProperties = {position: 'absolute', top: y + r.h / 2 - 20, ...(m.me ? {right: PADX + r.w + 14} : {left: x0 + r.w + 14})};
                return (
                  <React.Fragment key={r.i}>
                    {r.first && <div style={{position: 'absolute', top: y - NAME, left: x0 + BPX - 6, height: NAME, lineHeight: `${NAME - 4}px`, color: '#8e8e93', fontFamily: TXT, fontWeight: 600, fontSize: 27, opacity: clamp01(k * 2)}}>{m.who}</div>}
                    {face && lastOf && <img src={staticFile(face.src)} style={{position: 'absolute', left: PADX - 6, top: y + r.h - AV, width: AV, height: AV, borderRadius: AV / 2, objectFit: 'cover', opacity: clamp01(k * 2)}} />}
                    <div style={{position: 'absolute', top: y, ...(m.me ? {right: PADX} : {left: x0}), width: r.w, height: r.h, boxSizing: 'border-box', padding: `${BPY}px ${BPX}px`,
                      background: m.me ? BLUE : '#2c2c2e', color: '#fff', fontFamily: TXT, fontWeight: 600, fontSize: FS, lineHeight: `${LH}px`, whiteSpace: 'nowrap',
                      borderRadius: 38,
                      opacity: clamp01(k * 2), transform: `scale(${0.6 + 0.4 * outBack(k, m.hit ? 3 : 1.6)})`, transformOrigin: m.me ? '100% 100%' : '0% 100%'}}>
                      {r.lines.map((l, j) => <div key={j}>{l}</div>)}
                      {r.tail && <svg width={34} height={30} viewBox="0 0 34 30" style={{position: 'absolute', bottom: 0, ...(m.me ? {right: -11} : {left: -11, transform: 'scaleX(-1)'})}}>
                        <path d="M23 0 C23 16 26 25 34 29 C25 31 14 29 8 22 Z" fill={m.me ? BLUE : '#2c2c2e'} /></svg>}
                    </div>
                    {talking && k >= 1 && <div style={wave}><Wave t={t} /></div>}
                  </React.Fragment>
                );
              })}
            </div>
            <div style={{height: FOOT, display: 'flex', alignItems: 'center', gap: 16, padding: '0 24px 8px', boxSizing: 'border-box'}}>
              <svg width={62} height={62} viewBox="0 0 62 62"><circle cx={31} cy={31} r={31} fill="#2c2c2e" /><path d="M31 18v26M18 31h26" stroke="#8e8e93" strokeWidth={5} strokeLinecap="round" /></svg>
              <div style={{flex: 1, height: 64, borderRadius: 34, border: '2px solid #38383a', boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 22px 0 26px',
                color: '#6b6b70', fontFamily: TXT, fontWeight: 600, fontSize: 34}}>iMessage
                <svg width={26} height={38} viewBox="0 0 26 38" fill="none" stroke="#8e8e93" strokeWidth={3.5} strokeLinecap="round"><rect x={8} y={2} width={10} height={20} rx={5} /><path d="M2 16c0 8 5 12 11 12s11-4 11-12M13 28v8" /></svg>
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}
      {!ending && <Logo size={t < p.chatAt ? 92 : 62} y={1392} o={p.likeAt != null && t > p.likeAt - 0.1 && t < p.likeAt + 2.2 && bottom > 1200 ? 0 : 1} />}
      {p.likeAt != null && !ending && <Like s={t - p.likeAt} y={bottom + 40} />}

      {ending && (
        <AbsoluteFill>
          <Dim o={1} />
          <Title lines={p.end} top={p.cast.length > 3 ? 290 : 330} box={[820, p.cast.length > 3 ? 400 : 470]} k={outBack(clamp01(es / 0.26), 1.6) * (1 + 0.012 * es)} />
          <Cast cast={p.cast} mid={p.cast.length > 3 ? 1000 : 1040} k={(i) => outBack(clamp01((es - 0.1 - i * 0.08) / 0.28), 2)} />
          <Logo size={128} y={p.cast.length > 3 ? 1282 : 1255} k={outBack(clamp01((es - 0.3) / 0.3), 1.8)} o={es > 0.3 ? 1 : 0} />
        </AbsoluteFill>
      )}
      {p.cuts.map((c, i) => <Stripes key={i} t={t} cut={c} />)}

      {p.music && <Audio src={staticFile(p.music)} volume={0.1} />}
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {M.map((m, i) => <Sequence key={i} from={Math.round(m.at * fps)} durationInFrames={fps}><Audio src={staticFile(m.me ? 'sfx/sent.wav' : 'sfx/received.wav')} volume={0.22} /></Sequence>)}
      {M.filter((m) => m.hit).map((m, i) => <Sequence key={`h${i}`} from={Math.round((m.at + m.len) * fps)} durationInFrames={Math.round(1.2 * fps)}><Audio src={staticFile('sfx/impact.mp3')} volume={0.35} /></Sequence>)}
      {[...p.cuts.map((c) => c.at), Math.max(0, p.chatAt - 0.12), p.endAt - 0.05].map((x, i) => <Sequence key={`w${i}`} from={Math.round(x * fps)} durationInFrames={fps}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.4} /></Sequence>)}
      {p.likeAt != null && <Sequence from={Math.round((p.likeAt + 0.75) * fps)} durationInFrames={fps}><Audio src={staticFile('sfx/pop.wav')} volume={0.5} /></Sequence>}
    </AbsoluteFill>
  );
};
