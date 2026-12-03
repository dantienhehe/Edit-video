/** Shared building blocks for the "paper explainer" look (inspired by YouTube economics explainers):
 *  warm paper background, sticker headlines, highlighter blocks, hand-drawn arrows, pop-in cards. */
import React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Theme } from "./theme";

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export const usePop = (delay: number, damping = 12) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - delay, fps, config: { damping, mass: 0.6, stiffness: 160 } });
};

/** Exit fade for the last 8 frames so cuts feel soft. */
export const useExit = () => {
  const f = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return interpolate(f, [durationInFrames - 8, durationInFrames], [1, 0], clamp);
};

import { Camera, TransitionOverlay, Look, TypoText, parseTransition } from "./cinema";

/** Seeded pseudo-random (deterministic per frame render). */
const rnd = (seed: number) => { const x = Math.sin(seed * 9301 + 49297) * 233280; return x - Math.floor(x); };

/** Background. theme.bgStyle: "paper" (warm grain) | "grid" (white + perspective grid like the UniGroup guideline).
 *  theme.decor: floating brand-colour shapes near the edges. theme.transition === "wipe": brand-colour stripe wipe in/out. */
export const Paper: React.FC<{ c: Theme; children?: React.ReactNode; grid?: boolean; decor?: boolean }> = ({ c, children, grid, decor }) => {
  const { width, height, durationInFrames: D } = useVideoConfig();
  const f = useCurrentFrame();
  const style = (c as any).bgStyle || "paper";
  const line = (c as any).grid_line || c.bg_alt;
  const showDecor = decor ?? (c as any).decor ?? false;
  const vpx = width / 2, vpy = -height * 0.55; // vanishing point above the frame
  return (
    <AbsoluteFill style={{ background: c.bg, fontFamily: c.font, overflow: "hidden" }}>
      {style === "paper" && <svg width={width} height={height} style={{ position: "absolute", opacity: 0.18, mixBlendMode: "multiply" }}>
        <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="3" />
          <feColorMatrix type="saturate" values="0" /></filter>
        <rect width="100%" height="100%" filter="url(#grain)" /></svg>}
      {style === "grid" && <svg width={width} height={height} style={{ position: "absolute" }}>
        {Array.from({ length: 26 }, (_, i) => { const x = -width * 0.6 + (i / 25) * width * 2.2;
          return <line key={"v" + i} x1={vpx + (x - vpx) * 0.08} y1={0} x2={x} y2={height} stroke={line} strokeWidth={2} />; })}
        {Array.from({ length: 14 }, (_, i) => { const y = height * Math.pow(i / 13, 1.35);
          return <line key={"h" + i} x1={0} y1={y} x2={width} y2={y} stroke={line} strokeWidth={2} />; })}
      </svg>}
      {grid && style === "paper" && (
        <svg width={width} height={height} style={{ position: "absolute", opacity: 0.25 }}>
          <defs><pattern id="g" width={width / 32} height={width / 32} patternUnits="userSpaceOnUse">
            <path d={`M ${width / 32} 0 L 0 0 0 ${width / 32}`} fill="none" stroke={c.bg_alt} strokeWidth={2} /></pattern></defs>
          <rect width="100%" height="100%" fill="url(#g)" />
        </svg>
      )}
      {style === "paper" && <AbsoluteFill style={{ background: `radial-gradient(ellipse at center, transparent 55%, ${c.bg_alt}AA 100%)` }} />}
      {showDecor && <Decor c={c} />}
      <Camera c={c}>{children}</Camera>
      <Look c={c} />
      <TransitionOverlay c={c} />
      {(() => { const t = parseTransition((c as any).transition); const wi = t.inK === "wipe", wo = t.outK === "wipe";
        return wi || wo ? <Wipe c={c} f={f} D={D} mode={wi && wo ? "wipe" : wi ? "wipe-in" : "wipe-out"} /> : null; })()}
    </AbsoluteFill>
  );
};

/** Floating shapes near the frame edges: rings, dots, plus signs, sparkles — all palette colours. */
export const Decor: React.FC<{ c: Theme; n?: number }> = ({ c, n = 14 }) => {
  const f = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const u = Math.min(width, height);
  return <svg width={width} height={height} style={{ position: "absolute", left: 0, top: 0 }}>
    {Array.from({ length: n }, (_, i) => {
      // only the side bands (headers live at the top, captions at the bottom)
      const right = i % 2 === 0; const t = rnd(i + 1);
      const x = right ? width * (0.955 + rnd(i + 7) * 0.03) : width * (0.008 + rnd(i + 9) * 0.022);
      const y0 = height * (0.2 + t * 0.6);
      const y = y0 + Math.sin((f + i * 20) / 30) * u * 0.008; const rot = (f * (i % 2 ? 0.6 : -0.6) + i * 30);
      const col = c.series[i % c.series.length]; const s = u * (0.012 + rnd(i + 11) * 0.018);
      const pop = interpolate(f, [i * 2, i * 2 + 10], [0, 1], clamp);
      const kind = i % 4;
      return <g key={i} transform={`translate(${x} ${y}) rotate(${rot}) scale(${pop})`} opacity={0.75}>
        {kind === 0 && <circle r={s} fill="none" stroke={col} strokeWidth={s * 0.35} />}
        {kind === 1 && <circle r={s * 0.45} fill={col} />}
        {kind === 2 && <path d={`M ${-s} 0 H ${s} M 0 ${-s} V ${s}`} stroke={col} strokeWidth={s * 0.35} strokeLinecap="round" />}
        {kind === 3 && <path d={`M 0 ${-s * 1.3} Q 0 0 ${s * 1.3} 0 Q 0 0 0 ${s * 1.3} Q 0 0 ${-s * 1.3} 0 Q 0 0 0 ${-s * 1.3} Z`} fill={col} />}
      </g>;
    })}
  </svg>;
};

/** Diagonal brand stripes: cover at the end of a scene, uncover at the start of the next → seamless cut. */
export const Wipe: React.FC<{ c: Theme; f: number; D: number; mode?: string }> = ({ c, f, D, mode = "wipe" }) => {
  const { width, height } = useVideoConfig();
  const N = 7; const cols = [c.fg, c.accent, c.accent2];
  const ease = (t: number) => 1 - Math.pow(1 - t, 3);
  const items = cols.map((col, i) => {
    const lag = i * 1.5, lagOut = (2 - i) * 1.5;   // the top stripe finishes covering exactly on the last frame
    const inP = interpolate(f, [lag, N + lag], [0, 1], clamp);                         // reveal: stripes leave to the right
    const outP = interpolate(f, [D - 1 - N - lagOut, D - 1 - lagOut], [0, 1], clamp);  // cover: stripes enter from the left
    let x: number;
    if (f < D / 2) x = ease(inP) * width * 1.6;
    else x = -width * 1.6 + ease(outP) * width * 1.6;
    if (f < D / 2 && (inP >= 1 || mode === "wipe-out")) return null;
    if (f >= D / 2 && mode === "wipe-in") return null;
    if (f >= D / 2 && outP <= 0) return null;
    return <div key={i} style={{ position: "absolute", top: -height * 0.5, left: -width * 0.3 + x, width: width * 1.6, height: height * 2,
      background: col, transform: "skewX(-18deg)", zIndex: 50 + (f < D / 2 ? 3 - i : i) }} />;
  });
  return <>{items}</>;
};

/** Mascot presenter: bounces/squashes with the narration loudness (props.voiceEnv: one value 0..1 per frame). */
export const Presenter: React.FC<{ src: string; env?: number[]; height: number; side?: "left" | "right"; style?: React.CSSProperties; delay?: number }> =
  ({ src, env, height, side = "right", style, delay = 4 }) => {
    const f = useCurrentFrame();
    const s = usePop(delay, 12);
    const e = env && env.length ? (env[Math.min(f, env.length - 1)] || 0) : 0;
    const prev = env && env.length ? (env[Math.max(0, Math.min(f - 3, env.length - 1))] || 0) : 0;
    const talk = (e + prev) / 2;
    const idle = Math.sin(f / 10) * 0.006;
    return <div style={{ position: "absolute", bottom: 0, [side]: 0, transformOrigin: "bottom center", zIndex: 20,
      transform: `translateY(${(1 - s) * height * 0.7 - talk * height * 0.02}px) scale(${1 + idle}, ${1 + idle + talk * 0.025}) rotate(${Math.sin(f / 7) * talk * 2.5}deg)`,
      ...style } as React.CSSProperties}>
      <Img src={staticFile(src)} style={{ height, display: "block" }} />
    </div>;
  };

/** Bold headline on a block with a hard offset shadow — the "sticker" title. */
export const Sticker: React.FC<{ text: string; c: Theme; size: number; delay?: number; variant?: "solid" | "marker"; tilt?: number }> =
  ({ text, c, size, delay = 0, variant = "solid", tilt = -1.5 }) => {
    const typo = (c as any).typo || "pop";
    const s0 = usePop(delay, 10); const s = typo === "pop" ? s0 : Math.min(1, s0 * 1.6);
    const solid = variant === "solid";
    return (
      <div style={{ display: "inline-block", transform: `scale(${0.6 + 0.4 * s}) rotate(${tilt * s}deg)`, opacity: s }}>
        <div style={{
          background: solid ? c.fg : c.highlight, color: solid ? c.paper : c.fg, fontWeight: 900, fontSize: size,
          padding: `${size * 0.22}px ${size * 0.45}px`, borderRadius: size * 0.18, lineHeight: 1.15, textAlign: "center",
          boxShadow: `${size * 0.12}px ${size * 0.12}px 0 ${solid ? c.accent : c.fg}`, letterSpacing: -0.5, textWrap: "balance",
        }}>{typo === "pop" ? text : <TypoText text={text} mode={typo} delay={delay + 3} />}</div>
      </div>
    );
  };

/** Words with a highlighter swipe behind them. */
export const Highlight: React.FC<{ text: string; c: Theme; size: number; delay?: number; color?: string; weight?: number }> =
  ({ text, c, size, delay = 0, color, weight = 800 }) => {
    const f = useCurrentFrame();
    const w = interpolate(f, [delay, delay + 10], [0, 100], clamp);
    return (
      <span style={{ position: "relative", display: "inline-block", fontSize: size, fontWeight: weight, color: c.fg, padding: "0 0.15em" }}>
        <span style={{ position: "absolute", left: 0, bottom: "0.08em", height: "0.55em", width: `${w}%`, background: color || c.highlight,
          borderRadius: "0.1em", zIndex: 0 }} />
        <span style={{ position: "relative", zIndex: 1 }}>{text}</span>
      </span>
    );
  };

/** Hand-drawn style arrow that draws itself from (x1,y1) to (x2,y2). */
export const DrawnArrow: React.FC<{ x1: number; y1: number; x2: number; y2: number; color: string; width?: number; delay?: number; bend?: number }> =
  ({ x1, y1, x2, y2, color, width = 6, delay = 0, bend = 0.25 }) => {
    const f = useCurrentFrame();
    const p = interpolate(f, [delay, delay + 14], [0, 1], clamp);
    const mx = (x1 + x2) / 2 - (y2 - y1) * bend, my = (y1 + y2) / 2 + (x2 - x1) * bend;
    const ang = Math.atan2(y2 - my, x2 - mx), h = width * 4;
    const head = `M ${x2 - h * Math.cos(ang - 0.5)} ${y2 - h * Math.sin(ang - 0.5)} L ${x2} ${y2} L ${x2 - h * Math.cos(ang + 0.5)} ${y2 - h * Math.sin(ang + 0.5)}`;
    const { width: W, height: H } = useVideoConfig();
    return (
      <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none" }}>
        <path d={`M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round"
          pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
        <path d={head} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={p > 0.95 ? 1 : 0} />
      </svg>
    );
  };

/** Brand mascot / cut-out image that pops in and gently bobs. */
export const Character: React.FC<{ src: string; height: number; delay?: number; from?: "left" | "right" | "bottom"; style?: React.CSSProperties; bob?: boolean }> =
  ({ src, height, delay = 0, from = "bottom", style, bob = true }) => {
    const f = useCurrentFrame();
    const s = usePop(delay, 11);
    const off = (1 - s) * height * 0.6;
    const t = from === "left" ? `translateX(${-off}px)` : from === "right" ? `translateX(${off}px)` : `translateY(${off}px)`;
    const y = bob ? Math.sin((f - delay) / 9) * height * 0.008 : 0;
    return <Img src={staticFile(src)} style={{ height, opacity: s, transform: `${t} translateY(${y}px) rotate(${Math.sin(f / 23) * 1.2}deg)`, ...style }} />;
  };

export const Logo: React.FC<{ src?: string; width: number; style?: React.CSSProperties }> = ({ src, width, style }) =>
  src ? <Img src={staticFile(src)} style={{ width, ...style }} /> : null;

/** Even timing: spread n reveals across the first `share` of the scene. */
export const stagger = (i: number, n: number, duration: number, start = 6, share = 0.55) =>
  Math.round(start + (i * (duration * share - start)) / Math.max(n, 1));
