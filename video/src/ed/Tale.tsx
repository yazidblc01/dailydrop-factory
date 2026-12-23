// ---------- New GTA 6 formats (Dec 23 2026 test): full-screen bank gameplay + a narrator ----------
// mode 'confession': Leonida Confessions, a first-person confession read aloud; a post card for the hook, then big captions.
// mode 'choice': Leonida Would You Rather, 3 rounds of two choices, a 4-second countdown, then "comment your pick".
import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoOutro, clamp01, outBack, outCubic, smooth} from './kit';
import {MONT, NEO, useNeoFonts} from './neo';

type Sub = {a: number; b: number; text: string};
type Round = {a: string; b: string; start: number; cd: number; end: number};
export type TaleProps = {mode: 'confession' | 'choice'; gp: string[]; voice: string | null; music: string | null; subs: Sub[];
  card?: {user: string; title: string}; cardEnd?: number; rounds?: Round[]; pill: string; outroAt: number; duration: number};

const SEG = 17;
const Bg: React.FC<{gp: string[]}> = ({gp}) => {
  const {fps, durationInFrames} = useVideoConfig();
  const seg = SEG * fps, n = Math.ceil(durationInFrames / seg);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {gp.length > 0 && Array.from({length: n}).map((_, i) => (
        <Sequence key={i} from={i * seg} durationInFrames={seg} layout="none">
          <AbsoluteFill><OffthreadVideo src={staticFile(gp[i % gp.length])} muted style={{width: 1080, height: 1920, objectFit: 'cover'}} /></AbsoluteFill>
        </Sequence>))}
      <AbsoluteFill style={{background: 'linear-gradient(rgba(0,0,0,.35), rgba(0,0,0,0) 22%, rgba(0,0,0,0) 62%, rgba(0,0,0,.45))'}} />
    </AbsoluteFill>
  );
};

const Caption: React.FC<{subs: Sub[]; t: number; y: number}> = ({subs, t, y}) => {
  const s = subs.find((x) => t >= x.a && t < x.b);
  if (!s) return null;
  const pop = outBack(clamp01((t - s.a) / 0.18), 2.4);
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: y, textAlign: 'center', transform: `scale(${0.85 + 0.15 * pop})`}}>
      <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 84, lineHeight: 1.08, color: '#fff', textTransform: 'uppercase',
        WebkitTextStroke: '10px #000', paintOrder: 'stroke fill', textShadow: '0 8px 24px rgba(0,0,0,.6)'} as React.CSSProperties}>{s.text}</span>
    </div>
  );
};

const Pill: React.FC<{text: string; top: number}> = ({text, top}) => (
  <div style={{position: 'absolute', top, left: 0, right: 0, textAlign: 'center'}}>
    <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 30, letterSpacing: 4, color: '#fff', padding: '12px 28px', borderRadius: 999,
      background: 'rgba(255,79,168,.92)', boxShadow: '0 8px 30px rgba(255,79,168,.45)'}}>{text}</span>
  </div>
);

const PostCard: React.FC<{card: {user: string; title: string}; t: number; end: number}> = ({card, t, end}) => {
  const k = outBack(clamp01(t / 0.45), 1.6) * (1 - smooth(end - 0.3, end, t));
  if (k <= 0) return null;
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: 300, transform: `scale(${k})`, transformOrigin: '50% 0%',
      background: '#fff', borderRadius: 34, padding: '34px 40px 40px', boxShadow: '0 30px 80px rgba(0,0,0,.55)'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
        <div style={{width: 76, height: 76, borderRadius: 38, background: `linear-gradient(135deg, ${NEO.pink}, #ff9a3c)`, display: 'flex', alignItems: 'center',
          justifyContent: 'center', fontFamily: MONT, fontWeight: 900, fontSize: 38, color: '#fff'}}>{card.user.slice(0, 1).toUpperCase()}</div>
        <div>
          <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 30, color: '#14052a'}}>LEONIDA CONFESSIONS</div>
          <div style={{fontFamily: MONT, fontWeight: 800, fontSize: 26, color: '#7a6a90'}}>@{card.user}</div>
        </div>
      </div>
      <div style={{marginTop: 26, fontFamily: MONT, fontWeight: 900, fontSize: 50, lineHeight: 1.18, color: '#14052a'}}>{card.title}</div>
    </div>
  );
};

const Choices: React.FC<{rounds: Round[]; t: number}> = ({rounds, t}) => {
  const i = rounds.findIndex((r) => t < r.end);
  if (i < 0) return null;
  const r = rounds[i], since = t - r.start;
  const inK = outBack(clamp01(since / 0.4), 1.5);
  const left = Math.ceil(Math.max(0, r.cd + 4 - t));
  const counting = t >= r.cd && t < r.cd + 4;
  const done = t >= r.cd + 4;
  const card = (text: string, top: number, col: string, from: number) => (
    <div style={{position: 'absolute', left: 60, right: 60, top, height: 430, borderRadius: 40, display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: '0 50px', textAlign: 'center', background: `linear-gradient(160deg, ${col}ee, ${col}aa)`, boxShadow: '0 24px 70px rgba(0,0,0,.5)',
      transform: `translateX(${(1 - inK) * from}px)`, border: '4px solid rgba(255,255,255,.85)'}}>
      <span style={{fontFamily: MONT, fontWeight: 900, fontSize: text.length > 48 ? 56 : 66, lineHeight: 1.12, color: '#fff', textShadow: '0 4px 0 rgba(0,0,0,.35)'}}>{text}</span>
    </div>);
  return (
    <>
      <Pill text={`ROUND ${i + 1}/${rounds.length}`} top={200} />
      {card(r.a, 300, '#ff4fa8', -1200)}
      {card(r.b, 990, '#2f9cff', 1200)}
      <div style={{position: 'absolute', left: 540 - 85, top: 830, width: 170, height: 170, borderRadius: 85, background: counting ? '#ffd36a' : '#14052a',
        border: '6px solid #fff', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 10px 40px rgba(0,0,0,.6)',
        transform: `scale(${counting ? 1 + 0.08 * Math.sin((t - r.cd) * Math.PI * 2) : inK})`}}>
        <span style={{fontFamily: 'Anton', fontSize: counting ? 100 : 70, color: counting ? '#14052a' : '#fff'}}>{counting ? left : 'OR'}</span>
      </div>
      {done && <div style={{position: 'absolute', left: 0, right: 0, top: 1480, textAlign: 'center', transform: `scale(${outBack(clamp01((t - r.cd - 4) / 0.35), 2)})`}}>
        <span style={{fontFamily: MONT, fontWeight: 900, fontSize: 52, color: '#14052a', background: '#ffd36a', padding: '14px 30px', borderRadius: 18}}>COMMENT A OR B 👇</span>
      </div>}
    </>
  );
};

export const EdTale: React.FC<TaleProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useNeoFonts();
  const fade = 1 - smooth(p.outroAt - 0.2, p.outroAt, t);
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      {p.voice && <Audio src={staticFile(p.voice)} volume={1} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.voice ? 0.2 : 0.3} loop />}
      <Bg gp={p.gp} />
      <AbsoluteFill style={{opacity: fade}}>
        {p.mode === 'confession' && <>
          {p.card && <PostCard card={p.card} t={t} end={p.cardEnd ?? 4} />}
          {t >= (p.cardEnd ?? 4) - 0.2 && <Pill text={p.pill} top={210} />}
          <Caption subs={p.subs.filter((s) => s.a >= (p.cardEnd ?? 0) - 0.3)} t={t} y={880} />
        </>}
        {p.mode === 'choice' && <>
          <div style={{position: 'absolute', top: 96, left: 0, right: 0, textAlign: 'center', fontFamily: 'Anton', fontSize: 64, color: '#fff',
            WebkitTextStroke: '6px #000', paintOrder: 'stroke fill', opacity: outCubic(clamp01(t / 0.4))} as React.CSSProperties}>{p.pill}</div>
          <Choices rounds={p.rounds ?? []} t={t} />
        </>}
      </AbsoluteFill>
      <LogoOutro t={t} at={p.outroAt} />
    </AbsoluteFill>
  );
};
