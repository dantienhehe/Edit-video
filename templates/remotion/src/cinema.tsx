/** Cinematic layer shared by every Paper-based composition (brand colours only).
 *
 *  theme.transition  "<kind>" | "<kind>-in" | "<kind>-out"   (pipeline adds -in/-out on the last/first scene)
 *     overlays : wipe · fade · flash · iris
 *     content  : zoom · slide · whip · glitch
 *  theme.camera      push_in · pull_out · pan_left · pan_right · tilt_up · drift · handheld · punch · none
 *  theme.look        "film" | list/comma string of: letterbox · grain · vignette · light_leak
 *  theme.typo        pop (default) · typewriter · rise · slam · blur · stagger · scramble · bounce · arc · anticipate
 *                    (Sticker + KineticTitle). Mọi kiểu tuân 12 nguyên lý chuyển động: lấy đà, nén/giãn, đường cong,
 *                    quá đà rồi bật về, nhanh dần/chậm dần, nhịp dứt khoát (docs/EDITOR.md §8).
 */
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "./theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = (t: number) => 1 - Math.pow(1 - t, 3);
const easeIn = (t: number) => t * t * t;
const back = (t: number, k = 1.7) => { const x = Math.min(Math.max(t, 0), 1) - 1; return x * x * ((k + 1) * x + k) + 1; };
/** lò xo tắt dần: 0 → 1 có quá đà (follow through) */
const springy = (t: number, damp = 6, freq = 1.6) => t <= 0 ? 0 : 1 - Math.exp(-damp * t) * Math.cos(2 * Math.PI * freq * t);
/** nén/giãn theo nhịp nảy: >0 giãn dọc, <0 nén dọc */
const squash = (t: number, amt = 0.22, damp = 5.5, freq = 1.6) => t <= 0 ? 0 : amt * Math.exp(-damp * t) * Math.sin(2 * Math.PI * freq * t + 0.6);
const rnd = (s: number) => { const x = Math.sin(s * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
export const TN = 8; // frames per transition half

export const CONTENT_TRANSITIONS = ["zoom", "slide", "whip", "glitch"];
export const OVERLAY_TRANSITIONS = ["wipe", "fade", "flash", "iris"];

/** mode: "kind" (in+out) · "kind-in" · "kind-out" · "inKind>outKind" (per-scene; "none" allowed). */
export function parseTransition(mode: string | undefined): { inK: string; outK: string } {
  const m = String(mode || "none");
  if (m.includes(">")) { const [a, b] = m.split(">"); return { inK: a || "none", outK: b || "none" }; }
  const [kind, side] = m.split("-");
  return { inK: side === "out" ? "none" : kind, outK: side === "in" ? "none" : kind };
}

export function transitionState(mode: string | undefined, f: number, D: number) {
  const { inK, outK } = parseTransition(mode);
  const pin = inK !== "none" ? interpolate(f, [0, TN], [1, 0], clamp) : 0;              // 1 → 0 during the first frames
  const pout = outK !== "none" ? interpolate(f, [D - 1 - TN, D - 1], [0, 1], clamp) : 0; // 0 → 1 on the last frames
  // `kind` is whichever half is active right now (first half of the scene → in, second → out)
  const kind = f < D / 2 ? inK : outK;
  return { kind, inK, outK, pin: f < D / 2 ? pin : 0, pout: f >= D / 2 ? pout : 0 };
}

function cameraTransform(cam: string | undefined, f: number, D: number, W: number, H: number) {
  const t = D > 1 ? f / (D - 1) : 0;
  switch (cam) {
    case "push_in": return `scale(${1 + 0.08 * t})`;
    case "pull_out": return `scale(${1.08 - 0.08 * t})`;
    case "pan_left": return `scale(1.08) translateX(${(0.025 - 0.05 * t) * W}px)`;
    case "pan_right": return `scale(1.08) translateX(${(-0.025 + 0.05 * t) * W}px)`;
    case "tilt_up": return `scale(1.08) translateY(${(-0.025 + 0.05 * t) * H}px)`;
    case "drift": return `scale(1.04) translate(${Math.sin(f / 60) * W * 0.008}px, ${Math.cos(f / 75) * H * 0.008}px) rotate(${Math.sin(f / 90) * 0.4}deg)`;
    case "handheld": {
      const x = (Math.sin(f * 0.13) + 0.6 * Math.sin(f * 0.071 + 1.3)) * W * 0.0035;
      const y = (Math.cos(f * 0.11) + 0.5 * Math.sin(f * 0.057)) * H * 0.0035;
      return `scale(1.04) translate(${x}px, ${y}px) rotate(${Math.sin(f * 0.05) * 0.25}deg)`;
    }
    case "punch": {  // lấy đà (lùi nhẹ 3 khung) rồi giật vào, quá đà rồi về
      const pre = f < 3 ? 1 - 0.015 * Math.sin(Math.PI * f / 3) : 1;
      return `scale(${pre * (1 + 0.12 * (1 - back(interpolate(f - 3, [0, 12], [0, 1], clamp), 2.2)))})`;
    }
    default: return "";
  }
}

/** Wraps scene content: camera move + content-type transitions. */
export const Camera: React.FC<{ c: Theme; children?: React.ReactNode }> = ({ c, children }) => {
  const f = useCurrentFrame();
  const { width: W, height: H, durationInFrames: D } = useVideoConfig();
  const cam = cameraTransform((c as any).camera, f, D, W, H);
  const lb = looks(c).has("letterbox") ? 1 - 2 * letterboxBar(W, H) / H : 1;  // fit content inside the bars
  const { kind, pin, pout } = transitionState((c as any).transition, f, D);
  let tr = "", filter = "";
  if (kind === "zoom") {
    tr = `scale(${1 + 0.3 * pin + 0.4 * easeIn(pout)})`;
    const b = pin * 8 + pout * 14; if (b > 0.2) filter = `blur(${b}px)`;
  } else if (kind === "slide") {
    tr = `translateX(${W * ease(pin) - W * easeIn(pout)}px)`;
  } else if (kind === "whip") {
    tr = `translateX(${W * 0.45 * ease(pin) - W * 0.45 * easeIn(pout)}px)`;
    const b = (pin + pout) * 36; if (b > 0.5) filter = `blur(${b}px)`;
  } else if (kind === "glitch") {
    const p = Math.max(pin, pout);
    if (p > 0) {
      const k = Math.min(W, H) * 0.012 * p * (0.5 + rnd(f));
      tr = `translateX(${(rnd(f * 3.1) - 0.5) * W * 0.05 * p}px) skewX(${(rnd(f * 7.7) - 0.5) * 8 * p}deg)`;
      filter = `drop-shadow(${k}px 0 0 ${c.accent}) drop-shadow(${-k}px 0 0 ${(c as any).accent3 || c.fg})`;
    }
  }
  return <AbsoluteFill style={{ transform: `${tr} ${cam} ${lb < 1 ? `scale(${lb})` : ""}`.trim() || undefined, filter: filter || undefined, transformOrigin: "50% 50%" }}>
    {children}
  </AbsoluteFill>;
};

/** Overlay-type transitions (fade, flash, iris). The brand stripe wipe stays in kit.Wipe. */
export const TransitionOverlay: React.FC<{ c: Theme }> = ({ c }) => {
  const f = useCurrentFrame();
  const { width: W, height: H, durationInFrames: D } = useVideoConfig();
  const { kind, pin, pout } = transitionState((c as any).transition, f, D);
  const p = Math.max(pin, pout);
  if (p <= 0) return null;
  if (kind === "fade") return <AbsoluteFill style={{ background: c.bg, opacity: pin > 0 ? ease(pin) : easeIn(pout), zIndex: 60 }} />;
  if (kind === "flash") return <AbsoluteFill style={{ background: "#FFFFFF", opacity: pin > 0 ? pin : Math.pow(pout, 2), zIndex: 60 }} />;
  if (kind === "iris") {
    const r = Math.hypot(W, H) / 2 * (1 - (pin > 0 ? ease(pin) : easeIn(pout)));
    const m = `radial-gradient(circle at 50% 50%, transparent ${r}px, #000 ${r + 1.5}px)`;
    return <AbsoluteFill style={{ background: c.fg, zIndex: 60, WebkitMaskImage: m, maskImage: m } as React.CSSProperties} />;
  }
  return null;
};

const letterboxBar = (W: number, H: number) => W > H ? Math.max(0, (H - W / 2.2) / 2) : H * 0.045;

function looks(c: Theme): Set<string> {
  const raw = (c as any).look;
  const arr = Array.isArray(raw) ? raw : String(raw || "").split(/[,\s]+/);
  const s = new Set(arr.filter(Boolean));
  if (s.has("film")) { s.add("grain"); s.add("vignette"); s.add("letterbox"); }
  return s;
}

/** Finishing layer: letterbox bars, animated grain, vignette, light leak — brand colours only. */
export const Look: React.FC<{ c: Theme }> = ({ c }) => {
  const f = useCurrentFrame();
  const { width: W, height: H } = useVideoConfig();
  const L = looks(c);
  if (!L.size) return null;
  const bar = letterboxBar(W, H);
  return <>
    {L.has("light_leak") && <AbsoluteFill style={{ zIndex: 40, mixBlendMode: "screen", opacity: 0.38, pointerEvents: "none",
      background: `radial-gradient(ellipse at ${20 + 60 * (0.5 + 0.5 * Math.sin(f / 70))}% ${30 + 20 * Math.cos(f / 90)}%, ${c.accent2}AA, transparent 45%),
                   radial-gradient(ellipse at ${80 - 50 * (0.5 + 0.5 * Math.sin(f / 95))}% 80%, ${c.accent}88, transparent 50%)` }} />}
    {L.has("vignette") && <AbsoluteFill style={{ zIndex: 41, pointerEvents: "none",
      background: `radial-gradient(ellipse at center, transparent 55%, ${c.fg}40 100%)` }} />}
    {L.has("grain") && <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, zIndex: 42, opacity: 0.14, mixBlendMode: "multiply", pointerEvents: "none" }}>
      <filter id={`gr${f % 6}`}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={f % 6} />
        <feColorMatrix type="saturate" values="0" /></filter>
      <rect width="100%" height="100%" filter={`url(#gr${f % 6})`} /></svg>}
    {L.has("letterbox") && bar > 0 && <>
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: bar, background: c.fg, zIndex: 43 }} />
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: bar, background: c.fg, zIndex: 43 }} />
    </>}
  </>;
};

/** Animated text per theme.typo. Renders inline; size/colour come from the parent. */
export const TypoText: React.FC<{ text: string; mode?: string; delay?: number; step?: number }> = ({ text, mode = "pop", delay = 0, step }) => {
  const f = useCurrentFrame() - delay;
  const words = text.split(/(\s+)/);
  if (mode === "typewriter") {
    const n = Math.max(0, Math.floor(f * 1.6));
    const caret = f >= 0 && n < text.length + 8 && Math.floor(f / 8) % 2 === 0;
    return <span>{text.slice(0, n)}<span style={{ opacity: caret ? 1 : 0 }}>|</span></span>;
  }
  if (mode === "scramble") {
    const pool = text.replace(/\s/g, "") || "x";
    const done = Math.floor(Math.max(0, f) * 1.2);
    return <span>{Array.from(text).map((ch, i) => /\s/.test(ch) || i < done ? ch :
      f < 0 ? "" : pool[Math.floor(rnd(i * 31 + Math.floor(f / 2)) * pool.length)]).join("")}</span>;
  }
  if (mode === "stagger") {
    const chars = Array.from(text);
    return <span>{chars.map((ch, i) => {
      const p = ease(interpolate(f - i * (step ?? 1.2), [0, 9], [0, 1], clamp));
      return <span key={i} style={{ display: "inline-block", whiteSpace: "pre", opacity: p, transform: `translateY(${(1 - p) * -0.6}em) rotate(${(1 - p) * -12}deg)` }}>{ch}</span>;
    })}</span>;
  }
  let wi = 0;
  return <span>{words.map((w, i) => {
    if (/^\s+$/.test(w)) return <span key={i}>{w}</span>;
    const k = wi++, d = k * (step ?? 4);
    const p = interpolate(f - d, [0, mode === "slam" ? 6 : 10], [0, 1], clamp);
    let st: React.CSSProperties = { display: "inline-block" };
    if (mode === "rise") return <span key={i} style={{ display: "inline-block", overflow: "hidden", verticalAlign: "bottom", paddingBottom: "0.08em" }}>
      <span style={{ display: "inline-block", transform: `translateY(${(1 - ease(p)) * 110}%)` }}>{w}</span></span>;
    const ts = Math.max(0, f - d) / 30;  // giây kể từ khi từ này bắt đầu
    if (mode === "slam") {  // đập xuống rồi nén bẹp lúc chạm
      const q = p >= 1 ? -0.2 * Math.exp(-5 * (ts - 0.2)) * Math.cos(2 * Math.PI * 1.2 * (ts - 0.2)) : 0;
      st = { ...st, opacity: p > 0 ? 1 : 0, transformOrigin: "50% 90%", transform: `scale(${(1 + 1.4 * (1 - easeIn(p))) * (1 - q)}, ${(1 + 1.4 * (1 - easeIn(p))) * (1 + q)})` };
    } else if (mode === "blur") st = { ...st, opacity: ease(p), filter: `blur(${(1 - ease(p)) * 14}px)` };
    else if (mode === "bounce") {  // rơi từ trên, chạm đáy nén bẹp, nảy lại
      const fall = Math.min(ts / 0.22, 1), u = Math.max(ts - 0.22, 0);
      const y = fall < 1 ? -(1 - fall * fall) * 1.2 : -0.12 * Math.abs(Math.sin(Math.PI * Math.min(u * 1.6, 1))) * Math.exp(-3 * u);
      const q = fall < 1 ? 0.15 * fall : -0.28 * Math.exp(-4 * u) * Math.cos(2 * Math.PI * 1.4 * u);
      st = { ...st, opacity: f - d >= 0 ? 1 : 0, transformOrigin: "50% 100%", transform: `translateY(${y}em) scale(${1 - q}, ${1 + q})` };
    } else if (mode === "arc") {  // bay vào theo đường cong từ phải, nghiêng rồi thẳng lại
      const e = back(interpolate(f - d, [0, 12], [0, 1], clamp), 1.4), r = 1 - e;
      st = { ...st, opacity: ease(p), transform: `translate(${r * 2.2}em, ${-Math.sin(Math.PI * e) * 0.5}em) rotate(${r * 18}deg)` };
    } else if (mode === "anticipate") {  // lùi lại lấy đà rồi phóng lên
      const k = (f - d) / 12, w = 0.25;
      const y = k < 0 ? 0 : k < w ? 0.12 * Math.sin(Math.PI / 2 * k / w) : 0.12 - 0.12 * back((k - w) / (1 - w), 2.0);
      const q = k < w ? -0.12 * (k / w) : squash((k - w) * 0.4, 0.18);
      st = { ...st, opacity: k < 0 ? 0 : Math.min(1, 0.4 + k * 2), transformOrigin: "50% 100%", transform: `translateY(${y}em) scale(${1 - q}, ${1 + q})` };
    } else {  // pop mặc định: bật lò xo + nén/giãn nhẹ
      const sc = 0.6 + 0.4 * springy(ts, 7, 1.6), q = squash(ts, 0.16);
      st = { ...st, opacity: ease(p), transformOrigin: "50% 70%", transform: `translateY(${(1 - ease(p)) * 0.3}em) scale(${sc * (1 - q)}, ${sc * (1 + q)})` };
    }
    return <span key={i} style={st}>{w}</span>;
  })}</span>;
};
