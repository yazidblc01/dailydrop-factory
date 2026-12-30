// ---------- the start, the end and the like button around a finished video: GTA Evolution and the streamer clips (Dec 30 2026) ----------
// The same style as the stories: stacked title, sunset stripes, Vice Stories logo. Start: a blurred first picture with the show's name, the
// title, and either the games (a picture and its name each) or the streamer (face and name). The stripes slice into the video, and out of it
// into the end card. The title is there from the very first frame. Times in seconds, from engine/wrap.py.
import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {clamp01, outBack, outCubic} from './kit';
import {Face, Like, Logo, Stripes, Title, useFonts} from './ViceStory2';

export type Badge = {src: string; name: string[]};
export type EdWrapProps = {header: string; headerW: number; title: string[]; end: string[]; badges: Badge[]; face?: string | null; credit?: string | null;
  first: string; last: string; body: string; bodyAt: number; bodyDur: number; cutIn: number; cutOut: number; duration: number;
  likeAt?: number | null; likeX: number; likeY: number; voice?: string | null; sound: number};

const FAST: [number, number, number] = [0.2, 0.08, 0.22];                       // the stripes here: half a second, no words
const COLS = ['#FFC83C', '#FF7846', '#F03C78'];

const Header: React.FC<{t: string; w: number; y: number; k: number}> = ({t, w, y, k}) => (       // the show's name, where the video's own header is
  <div style={{position: 'absolute', left: 0, top: y, width: 1080, transform: `scale(${k})`}}>
    {COLS.map((c, i) => <div key={c} style={{position: 'absolute', left: 540 - w / 2, top: 74 + i * 12, width: w, height: 9, borderRadius: 5, background: c}} />)}
    <div style={{position: 'relative', textAlign: 'center', fontFamily: 'VS2 Brush', fontSize: 92, lineHeight: 1.2, color: '#fff', whiteSpace: 'nowrap', textShadow: '6px 6px 0 #3c0a46'}}>{t}</div>
  </div>
);

const Games: React.FC<{badges: Badge[]; y: number; k: (i: number) => number}> = ({badges, y, k}) => {
  const n = badges.length, z = n > 2 ? 240 : 290, gap = n > 2 ? 12 : 40, w = n * z + (n - 1) * gap;
  return <>{badges.map((b, i) => {
    const x = 540 - w / 2 + i * (z + gap), two = b.name.length > 1;
    return (
      <React.Fragment key={i}>
        <Face src={b.src} x={x} y={y} z={z} k={k(i)} />
        {k(i) > 0 && <Title lines={b.name} cx={x + z / 2} top={y + z - 14} box={[z * 0.94, two ? 116 : 92]} k={k(i)} />}
      </React.Fragment>
    );
  })}</>;
};

const Streamer: React.FC<{face?: string | null; credit: string; y: number; k: number}> = ({face, credit, y, k}) => (
  <>
    {face && <Face src={face} x={382} y={y} z={316} k={k} />}
    <div style={{position: 'absolute', left: 0, top: face ? y + 350 : y + 130, width: 1080, textAlign: 'center', transform: `scale(${k})`}}>
      <span style={{display: 'inline-block', background: '#9146FF', color: '#fff', fontFamily: 'VS2 Text', fontWeight: 600, fontSize: face ? 44 : 56, lineHeight: 1.2, padding: '12px 34px', borderRadius: 44,
        boxShadow: '0 10px 30px rgba(0,0,0,.5)'}}>{credit}</span>
    </div>
  </>
);

const Back: React.FC<{src: string; k: number}> = ({src, k}) => (
  <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
    <img src={staticFile(src)} style={{width: 1080, height: 1920, objectFit: 'cover', filter: 'blur(12px) brightness(.38)', transform: `scale(${1.06 + 0.03 * k})`}} />
  </AbsoluteFill>
);

export const EdWrap: React.FC<EdWrapProps> = (p) => {
  const ready = useFonts();
  const {fps} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  if (!ready) return null;
  const half = FAST[0] + FAST[1] / 2, endAt = p.cutOut + half, es = t - endAt, starting = t < p.bodyAt, ending = es >= 0;
  const three = p.badges.length > 2;                                             // the names sit under the bubbles, nothing covers a face
  const bottom = p.badges.length ? (three ? 1005 : 975) : 912, eBottom = p.badges.length ? (three ? 870 : 840) : 800;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Sequence from={Math.round(p.bodyAt * fps)} durationInFrames={Math.round(p.bodyDur * fps)}>
        <OffthreadVideo src={staticFile(p.body)} volume={p.sound} style={{width: 1080, height: 1920, objectFit: 'cover'}} />
      </Sequence>
      {starting && (
        <AbsoluteFill>
          <Back src={p.first} k={t} />
          <Header t={p.header} w={p.headerW} y={262} k={1} />
          <Title lines={p.title} top={428} box={[800, p.title.length > 2 ? 500 : 425]} k={1 + 0.05 * (1 - outCubic(clamp01(t / 0.2))) + 0.02 * t} />
          {p.badges.length ? <Games badges={p.badges} y={bottom} k={(i) => 0.8 + 0.2 * outBack(clamp01((t - i * 0.12) / 0.26), 2.4)} />
            : p.credit && <Streamer face={p.face} credit={p.credit} y={bottom} k={0.85 + 0.15 * outBack(clamp01(t / 0.28), 2.2)} />}
          <Logo size={92} y={1392} />
        </AbsoluteFill>
      )}
      {!starting && !ending && p.likeAt != null && <Like s={t - p.likeAt} x={p.likeX} y={p.likeY} />}
      {ending && (
        <AbsoluteFill>
          <Back src={p.last} k={es} />
          <Title lines={p.end} top={330} box={[800, p.end.length > 2 ? 490 : 400]} k={outBack(clamp01((es - 0.05) / 0.26), 1.6) * (1 + 0.012 * es)} />
          {p.badges.length ? <Games badges={p.badges} y={eBottom} k={(i) => outBack(clamp01((es - 0.15 - i * 0.08) / 0.26), 2)} />
            : p.credit && <Streamer face={p.face} credit={p.credit} y={eBottom} k={outBack(clamp01((es - 0.15) / 0.28), 2)} />}
          <Logo size={128} y={1255} k={outBack(clamp01((es - 0.3) / 0.3), 1.8)} o={es > 0.3 ? 1 : 0} />
        </AbsoluteFill>
      )}
      <Stripes t={t} cut={{at: p.cutIn, label: ''}} times={FAST} />
      <Stripes t={t} cut={{at: p.cutOut, label: ''}} times={FAST} />
      {p.voice && <Audio src={staticFile(p.voice)} />}
      {[p.cutIn, p.cutOut].map((x, i) => <Sequence key={i} from={Math.round(x * fps)} durationInFrames={fps}><Audio src={staticFile('sfx/whoosh.mp3')} volume={0.45} /></Sequence>)}
      {p.likeAt != null && <Sequence from={Math.round((p.likeAt + 0.75) * fps)} durationInFrames={fps}><Audio src={staticFile('sfx/pop.wav')} volume={0.4} /></Sequence>}
    </AbsoluteFill>
  );
};
