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

export const Paper: React.FC<{ c: Theme; children?: React.ReactNode; grid?: boolean }> = ({ c, children, grid }) => {
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: c.bg, fontFamily: c.font, overflow: "hidden" }}>
      {/* paper grain */}
      <svg width={width} height={height} style={{ position: "absolute", opacity: 0.18, mixBlendMode: "multiply" }}>
        <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="3" />
          <feColorMatrix type="saturate" values="0" /></filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
      {grid && (
        <svg width={width} height={height} style={{ position: "absolute", opacity: 0.25 }}>
          <defs><pattern id="g" width={width / 32} height={width / 32} patternUnits="userSpaceOnUse">
            <path d={`M ${width / 32} 0 L 0 0 0 ${width / 32}`} fill="none" stroke={c.bg_alt} strokeWidth={2} /></pattern></defs>
          <rect width="100%" height="100%" fill="url(#g)" />
        </svg>
      )}
      {/* soft vignette */}
      <AbsoluteFill style={{ background: `radial-gradient(ellipse at center, transparent 55%, ${c.bg_alt}AA 100%)` }} />
      {children}
    </AbsoluteFill>
  );
};

/** Bold headline on a block with a hard offset shadow — the "sticker" title. */
export const Sticker: React.FC<{ text: string; c: Theme; size: number; delay?: number; variant?: "solid" | "marker"; tilt?: number }> =
  ({ text, c, size, delay = 0, variant = "solid", tilt = -1.5 }) => {
    const s = usePop(delay, 10);
    const solid = variant === "solid";
    return (
      <div style={{ display: "inline-block", transform: `scale(${0.6 + 0.4 * s}) rotate(${tilt * s}deg)`, opacity: s }}>
        <div style={{
          background: solid ? c.fg : c.highlight, color: solid ? c.paper : c.fg, fontWeight: 900, fontSize: size,
          padding: `${size * 0.22}px ${size * 0.45}px`, borderRadius: size * 0.18, lineHeight: 1.15, textAlign: "center",
          boxShadow: `${size * 0.12}px ${size * 0.12}px 0 ${solid ? c.accent : c.fg}`, letterSpacing: -0.5,
        }}>{text}</div>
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
