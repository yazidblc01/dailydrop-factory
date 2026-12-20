// ---------- The cover of a reel (Instagram and Facebook use it as the thumbnail, the grids crop it to 3:4) ----------
//   still: the title over a frame of the reel (the scene sells it: skits, texts)
//   text:  the title and one big number on the palette's backdrop (data and money reels)
// Everything that matters sits inside y 240..1680, the part a 3:4 grid keeps.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, staticFile} from 'remotion';
import {useNeoFonts} from './neo';
import {Backdrop, PAL, PalName, SANS, useEdFonts} from './kit';

export type CoverProps = {kind: 'still' | 'text' | 'vhs'; pal: PalName; a: string; b?: string; big?: string; bg?: string; cropTop?: number;
  series?: string; foot?: string; ink?: string; shot?: string};

// Dec 20: the VHS tape cover for every format: a tape label (sunset stripes, series in brush script, the title in the series' ink,
// tape number), REC above, PLAY below, an optional big line under the label (races) and the moment's screenshot on clip labels
const SUN = ['#FF4FA8', '#FF7A6A', '#FFA650', '#FFD36A'];
const useVhsFonts = () => {
  const [handle] = useState(() => delayRender('vhs fonts'));
  useEffect(() => {
    const faces = [new FontFace('Kaushan Script', `url(${staticFile('fonts/kaushan-script-latin-400-normal.woff2')})`, {weight: '400'}),
      new FontFace('Inter', `url(${staticFile('fonts/inter-latin-800-normal.woff2')})`, {weight: '800'}),
      new FontFace('JetBrains Mono', `url(${staticFile('fonts/jetbrains-mono-latin-700-normal.woff2')})`, {weight: '700'})];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => (document.fonts as any).add(f)); continueRender(handle); })
      .catch(() => continueRender(handle));
  }, [handle]);
};
const Vhs: React.FC<CoverProps> = ({a, big, series, foot, ink = '#C82878', shot}) => {
  useNeoFonts();
  useVhsFonts();
  const t = a.length > 26 ? 96 : a.length > 18 ? 120 : 150;
  return (
    <AbsoluteFill style={{background: '#140a20'}}>
      <Img src={staticFile('neo/miami_dof.jpg')} style={{position: 'absolute', width: 1080, height: 1920, opacity: 0.4}} />
      <AbsoluteFill style={{display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 44, padding: '240px 0'}}>
        {!shot && <div style={{display: 'flex', alignItems: 'center', gap: 16, fontFamily: 'Inter', fontWeight: 800, fontSize: 64, color: '#FF3C3C'}}>
          <div style={{width: 44, height: 44, borderRadius: 22, background: '#FF3C3C'}} />REC</div>}
        <div style={{width: 920, borderRadius: 48, background: '#F0EADC', overflow: 'hidden', paddingBottom: 56}}>
          <div style={{height: 80}} />
          {SUN.map((c) => <div key={c} style={{height: 20, background: c, marginBottom: 20}} />)}
          <div style={{padding: '40px 60px 0'}}>
            {shot && <Img src={staticFile(shot)} style={{width: 800, height: 450, objectFit: 'cover', border: '6px solid #12021f', marginBottom: 40}} />}
            <div style={{fontFamily: 'Kaushan Script', fontSize: 88, color: '#12021f', lineHeight: 1.2}}>{series}</div>
            <div style={{fontFamily: 'Kaushan Script', fontSize: t, color: ink, lineHeight: 1.15, marginTop: 10}}>{a}</div>
            <div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 54, color: '#12021f', marginTop: 34}}>{foot}</div>
          </div>
        </div>
        {big && <div style={{padding: '24px 56px', borderRadius: 32, background: '#050a0e', border: '8px solid #3c4650',
          fontFamily: 'JetBrains Mono', fontWeight: 700, fontSize: Math.min(170, Math.floor(800 / (big.length * 0.6))), lineHeight: 1.1, color: '#96F0FF', whiteSpace: 'nowrap',
          textShadow: '0 0 18px rgba(79,224,255,.9), 0 0 40px rgba(79,224,255,.5)'}}>{big}</div>}{/* Dec 20: the VCR counter (M3) */}
        <div style={{display: 'flex', alignItems: 'center', gap: 24, fontFamily: 'Anton', fontSize: 130, color: '#fff', lineHeight: 1}}>PLAY
          <div style={{width: 0, height: 0, borderTop: '50px solid transparent', borderBottom: '50px solid transparent', borderLeft: '75px solid #fff'}} /></div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const size = (n: number, base: number) => (n > 46 ? base * 0.72 : n > 32 ? base * 0.86 : base);

export const Cover: React.FC<CoverProps> = (props) => {
  const {kind, pal, a, b = '', big, bg, cropTop = 560} = props;
  useEdFonts();
  const P = PAL[pal] ?? PAL.paper;
  const len = a.length + b.length;
  if (kind === 'vhs') return <Vhs {...props} />;
  if (kind === 'still' && bg) {
    return (
      <AbsoluteFill style={{background: '#170828'}}>
        {/* the frame from cropTop down (below its own title), so only the scene shows */}
        <div style={{position: 'absolute', left: 0, top: 640, width: 1080, height: 1280, overflow: 'hidden'}}>
          <Img src={staticFile(bg)} style={{position: 'absolute', left: 0, top: -cropTop, width: 1080, height: 1920}} />
        </div>
        <AbsoluteFill style={{background: 'linear-gradient(180deg, #170828 0%, #170828 34%, rgba(23,8,40,0) 50%)'}} />
        <div style={{position: 'absolute', top: 300, left: 60, right: 60, textAlign: 'center', fontFamily: 'Instrument Serif', fontSize: size(len, 124),
          lineHeight: 1, letterSpacing: '-0.02em', color: '#FFF3EA', textShadow: '0 6px 30px rgba(10,0,20,0.6)'}}>
          {a}{b && <><br /><i style={{color: '#FF4FA0'}}>{b}</i></>}
        </div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{background: P.bg}}>
      <Backdrop P={P} horizon={0.5} />
      {pal === 'vice' && <AbsoluteFill style={{background: 'rgba(20,6,40,0.25)'}} />}
      <div style={{position: 'absolute', top: big ? 500 : 640, left: 60, right: 60, textAlign: 'center', fontFamily: P.display, fontWeight: P.dWeight,
        fontSize: size(len, big ? 128 : 156), lineHeight: 1.02, letterSpacing: '-0.02em', color: P.ink}}>
        {a}{b && <><br /><i style={{color: P.accent}}>{b}</i></>}
      </div>
      {big && <div style={{position: 'absolute', top: 1080, left: 0, right: 0, textAlign: 'center', fontFamily: SANS, fontWeight: 900,
        fontSize: big.length > 8 ? 130 : 180, color: P.ink}}>{big}</div>}
    </AbsoluteFill>
  );
};
