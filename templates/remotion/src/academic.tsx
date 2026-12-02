/** Academic-writing explainer scenes (abstract structure, mapping findings → implications, checklists).
 *  Visual language follows the UniGroup social-post guideline: white perspective grid, coloured label chips
 *  on the left with arrows into tinted text blocks, highlighter on the key phrase. */
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import * as Icons from "lucide-react";
import { BaseProps, Theme, useThemeOf } from "./theme";
import { clamp, DrawnArrow, Paper, Presenter, stagger, Sticker, usePop } from "./kit";

const useU = () => { const { width, height } = useVideoConfig(); return { width, height, u: Math.min(width, height) }; };
const ease = (t: number) => 1 - Math.pow(1 - t, 3);

/** Text where listed phrases get a marker swipe (in order, starting at `delay`). */
export const RichText: React.FC<{ text: string; marks?: string[]; delay: number; c: Theme; size: number; markColor: string; weight?: number }> =
  ({ text, marks = [], delay, c, size, markColor, weight = 600 }) => {
    const f = useCurrentFrame();
    const pieces: { t: string; k: number }[] = [];
    let rest = text;
    while (rest.length) {
      let best = -1, bi = -1;
      marks.forEach((m, i) => { const at = rest.indexOf(m); if (at !== -1 && (best === -1 || at < best)) { best = at; bi = i; } });
      if (bi === -1) { pieces.push({ t: rest, k: -1 }); break; }
      if (best > 0) pieces.push({ t: rest.slice(0, best), k: -1 });
      pieces.push({ t: marks[bi], k: bi });
      rest = rest.slice(best + marks[bi].length);
    }
    return <span style={{ fontSize: size, fontWeight: weight, color: c.fg, lineHeight: 1.45 }}>
      {pieces.map((p, i) => {
        if (p.k < 0) return <span key={i}>{p.t}</span>;
        const st = delay + p.k * 10;
        const w = interpolate(f, [st, st + 9], [0, 100], clamp);
        return <span key={i} style={{ fontWeight: 800, backgroundImage: `linear-gradient(${markColor}, ${markColor})`, backgroundRepeat: "no-repeat",
          backgroundSize: `${w}% 0.6em`, backgroundPosition: "0 88%", boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone",
          padding: "0 0.08em", borderRadius: "0.12em" } as React.CSSProperties}>{p.t}</span>;
      })}
    </span>;
  };

const NumberBadge: React.FC<{ n: number | string; c: Theme; size: number; delay?: number }> = ({ n, c, size, delay = 0 }) => {
  const s = usePop(delay, 9);
  return <div style={{ width: size, height: size, borderRadius: "50%", background: c.accent, color: "#FFFFFF", fontWeight: 900, fontSize: size * 0.55,
    display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${s}) rotate(${(1 - s) * -90}deg)`,
    boxShadow: `${size * 0.06}px ${size * 0.06}px 0 ${c.fg}`, flexShrink: 0 }}>{n}</div>;
};

const Header: React.FC<{ n?: number | string; text: string; c: Theme; u: number; width: number }> = ({ n, text, c, u, width }) => (
  <div style={{ position: "absolute", top: u * 0.055, left: width * 0.04, display: "flex", alignItems: "center", gap: u * 0.025, zIndex: 5 }}>
    {n !== undefined && <NumberBadge n={n} c={c} size={u * 0.1} />}
    <Sticker text={text} c={c} size={u * 0.048} delay={4} tilt={-1} />
  </div>
);

const TipNote: React.FC<{ text: string; c: Theme; u: number; x: number; y: number; delay: number; w: number }> = ({ text, c, u, x, y, delay, w }) => {
  const s = usePop(delay, 10);
  return <div style={{ position: "absolute", left: x, top: y, width: w, transform: `rotate(${3 + (1 - s) * 10}deg) scale(${s})`, opacity: s, zIndex: 6 }}>
    <div style={{ position: "absolute", top: -u * 0.018, left: "35%", width: "30%", height: u * 0.035, background: c.highlight, opacity: 0.85, transform: "rotate(-4deg)" }} />
    <div style={{ background: c.paper, border: `${u * 0.004}px solid ${c.accent2}`, borderRadius: u * 0.012, padding: u * 0.025,
      boxShadow: `${u * 0.01}px ${u * 0.01}px 0 ${c.accent2}`, fontSize: u * 0.03, fontWeight: 800, color: c.fg, lineHeight: 1.3 }}>
      <Icons.Lightbulb size={u * 0.04} color={c.accent2} style={{ verticalAlign: "middle", marginRight: u * 0.01 }} />{text}</div>
  </div>;
};

/* ---------- 1. Six parts → three questions ---------- */
export type SixToThreeProps = BaseProps & { title?: string; parts: { label: string; fill: string; border: string }[]; questions: string[] };
export const SixToThree: React.FC<SixToThreeProps> = ({ title, parts, questions, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useU();
  const { durationInFrames: D } = useVideoConfig();
  const move = ease(interpolate(f, [D * 0.42, D * 0.42 + 18], [0, 1], clamp));
  const chipW = width * 0.135, chipH = u * 0.085;
  return <Paper c={c}>
    <AbsoluteFill>
      {title && <Header text={title} c={c} u={u} width={width} />}
      {questions.map((q, k) => { const op = interpolate(f, [D * 0.42 + 6 + k * 5, D * 0.42 + 16 + k * 5], [0, 1], clamp);
        const cx = width * (0.2 + k * 0.3);
        return <div key={k} style={{ position: "absolute", left: cx - width * 0.135, top: height * 0.27, width: width * 0.27, height: height * 0.52,
          background: c.paper, border: `${u * 0.005}px solid ${c.fg}`, borderRadius: u * 0.03, boxShadow: `${u * 0.014}px ${u * 0.014}px 0 ${c.fg}`,
          opacity: op, transform: `translateY(${(1 - op) * 40}px)`, padding: u * 0.03, boxSizing: "border-box" }}>
          <div style={{ display: "flex", gap: u * 0.015, alignItems: "flex-start" }}>
            <NumberBadge n={k + 1} c={c} size={u * 0.07} delay={Math.round(D * 0.42) + k * 5} />
            <div style={{ fontSize: u * 0.034, fontWeight: 900, color: c.fg, lineHeight: 1.2 }}>{q}</div></div>
        </div>; })}
      {parts.map((p, i) => {
        const s = usePop(stagger(i, parts.length, D, 8, 0.32), 11);
        const x0 = width * 0.06 + i * (width * 0.88 - chipW) / 5, y0 = height * 0.48;
        const k = Math.floor(i / 2), cx = width * (0.2 + k * 0.3);
        const x1 = cx - chipW / 2, y1 = height * 0.5 + (i % 2) * chipH * 1.35;
        return <div key={i} style={{ position: "absolute", left: x0 + (x1 - x0) * move, top: y0 + (y1 - y0) * move, width: chipW, height: chipH,
          background: p.fill, border: `${u * 0.005}px solid ${p.border}`, borderRadius: u * 0.012, display: "flex", alignItems: "center",
          justifyContent: "center", fontWeight: 800, fontSize: u * 0.032, color: c.fg, transform: `scale(${s}) rotate(${(1 - move) * (i % 2 ? 3 : -3)}deg)`,
          zIndex: 4 }}>{p.label}</div>;
      })}
    </AbsoluteFill>
  </Paper>;
};

/* ---------- 2. One question: label chips → tinted example sentences with marked key phrases ---------- */
export type AbstractPartProps = BaseProps & { number: number; question: string; tip?: string; note?: string;
  parts: { label: string; sub?: string; fill: string; border: string; mark: string; text: string; marks?: string[] }[] };
export const AbstractPart: React.FC<AbstractPartProps> = ({ number, question, parts, tip, note, presenter, voiceEnv, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useU();
  const { durationInFrames: D } = useVideoConfig();
  const top = height * 0.24, gap = u * 0.035;
  return <Paper c={c}>
    <AbsoluteFill>
      <Header n={number} text={question} c={c} u={u} width={width} />
      <div style={{ position: "absolute", left: width * 0.04, top, width: width * 0.68, display: "flex", flexDirection: "column", gap }}>
        {parts.map((p, i) => {
          const d = stagger(i, parts.length, D, 12, 0.42);
          const chip = usePop(d, 11);
          const fill = ease(interpolate(f, [d + 6, d + 18], [0, 1], clamp));
          const txt = interpolate(f, [d + 10, d + 20], [0, 1], clamp);
          return <div key={i} style={{ display: "flex", alignItems: "center", gap: u * 0.02 }}>
            <div style={{ width: width * 0.13, flexShrink: 0, transform: `scale(${chip})`, opacity: chip, textAlign: "center",
              background: p.fill, border: `${u * 0.005}px solid ${p.border}`, borderRadius: u * 0.01, padding: `${u * 0.016}px ${u * 0.01}px` }}>
              <div style={{ fontWeight: 900, fontSize: u * 0.03, color: c.fg }}>{p.label}</div>
              {p.sub && <div style={{ fontWeight: 700, fontSize: u * 0.021, color: c.fg, opacity: 0.8 }}>{p.sub}</div>}
            </div>
            <svg width={u * 0.05} height={u * 0.03} style={{ flexShrink: 0, opacity: chip }}>
              <path d={`M 0 ${u * 0.015} H ${u * 0.04 * chip} M ${u * 0.03} ${u * 0.004} L ${u * 0.045} ${u * 0.015} L ${u * 0.03} ${u * 0.026}`}
                stroke={p.border} strokeWidth={u * 0.005} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
            <div style={{ position: "relative", flex: 1, padding: `${u * 0.02}px ${u * 0.025}px`, borderRadius: u * 0.008, overflow: "hidden" }}>
              <div style={{ position: "absolute", inset: 0, background: p.fill, transformOrigin: "left", transform: `scaleX(${fill})` }} />
              <div style={{ position: "relative", opacity: txt }}>
                <RichText text={p.text} marks={p.marks} delay={d + 22} c={c} size={u * 0.034} markColor={p.mark} /></div>
            </div>
          </div>;
        })}
      </div>
      {tip && <TipNote text={tip} c={c} u={u} x={width * 0.42} y={height * 0.64} w={width * 0.3} delay={Math.round(D * 0.5)} />}
      {note && <div style={{ position: "absolute", left: width * 0.04, bottom: height * 0.12, fontSize: u * 0.022, fontStyle: "italic", color: c.muted, fontWeight: 600 }}>{note}</div>}
      {presenter && <Presenter src={presenter} env={voiceEnv} height={height * 0.6} style={{ right: width * 0.02 }} />}
    </AbsoluteFill>
  </Paper>;
};

/* ---------- 3. Findings → implications, one arrow per pair ---------- */
export type FindingsMapProps = BaseProps & { number?: number; question: string; leftTitle: string; rightTitle: string;
  pairs: { icon: string; finding: string; implication: string }[] };
export const FindingsMap: React.FC<FindingsMapProps> = ({ number, question, leftTitle, rightTitle, pairs, presenter, voiceEnv, theme }) => {
  const c = useThemeOf(theme); const { u, width, height } = useU(); const { durationInFrames: D } = useVideoConfig();
  const L = width * 0.04, W = width * 0.28, R = width * 0.43, rowH = height * 0.16, top = height * 0.3;
  const cols = [c.fg, c.accent, c.accent3];
  return <Paper c={c}>
    <AbsoluteFill>
      <Header n={number} text={question} c={c} u={u} width={width} />
      {[[leftTitle, L], [rightTitle, R]].map(([t, x], k) => <div key={k} style={{ position: "absolute", left: x as number, top: height * 0.215, width: W,
        textAlign: "center", fontWeight: 900, fontSize: u * 0.03, color: k ? c.accent : c.fg, letterSpacing: 2, opacity: usePop(6 + k * 4) }}>{(t as string).toUpperCase()}</div>)}
      {pairs.map((p, i) => {
        const dl = stagger(i, pairs.length, D, 10, 0.3), dr = dl + Math.round(D * 0.22);
        const sl = usePop(dl, 12), sr = usePop(dr, 12); const y = top + i * rowH * 1.08; const Ico = (Icons as any)[p.icon] || Icons.Sparkles;
        const card = (s: number, txt: string, filled: boolean, x: number, withIcon: boolean) =>
          <div style={{ position: "absolute", left: x, top: y, width: W, height: rowH, background: filled ? cols[i % 3] : c.paper, borderRadius: u * 0.02,
            border: `${u * 0.005}px solid ${cols[i % 3]}`, boxShadow: `${u * 0.01}px ${u * 0.01}px 0 ${cols[i % 3]}`, display: "flex", alignItems: "center",
            gap: u * 0.02, padding: `0 ${u * 0.025}px`, boxSizing: "border-box", transform: `translateX(${(1 - s) * (withIcon ? -80 : 80)}px)`, opacity: s }}>
            {withIcon && <div style={{ background: c.paper, borderRadius: "50%", width: u * 0.085, height: u * 0.085, display: "flex", alignItems: "center",
              justifyContent: "center", flexShrink: 0 }}><Ico size={u * 0.05} color={cols[i % 3]} strokeWidth={2.4} /></div>}
            <div style={{ fontWeight: 800, fontSize: u * 0.029, lineHeight: 1.25, color: filled ? "#FFFFFF" : c.fg }}>{txt}</div></div>;
        return <React.Fragment key={i}>
          {card(sl, p.finding, true, L, true)}
          <DrawnArrow x1={L + W + u * 0.015} y1={y + rowH / 2} x2={R - u * 0.015} y2={y + rowH / 2} color={cols[i % 3]} width={u * 0.006} delay={dr - 12} bend={0.06} />
          {card(sr, p.implication, false, R, false)}
        </React.Fragment>;
      })}
      {presenter && <Presenter src={presenter} env={voiceEnv} height={height * 0.6} style={{ right: width * 0.01 }} />}
    </AbsoluteFill>
  </Paper>;
};

/* ---------- 4. Checklist of links that must "click" ---------- */
export type CheckChainProps = BaseProps & { title: string; links: { a: string; b: string }[]; footer?: string };
export const CheckChain: React.FC<CheckChainProps> = ({ title, links, footer, presenter, voiceEnv, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useU(); const { durationInFrames: D } = useVideoConfig();
  const chipW = width * 0.22;
  return <Paper c={c}>
    <AbsoluteFill>
      <Header text={title} c={c} u={u} width={width} />
      {links.map((l, i) => {
        const d = stagger(i, links.length, D, 12, 0.6); const s = usePop(d, 12); const ok = usePop(d + 14, 8); const y = height * (0.27 + i * 0.17);
        const join = ease(interpolate(f, [d + 4, d + 14], [0, 1], clamp));
        const chip = (txt: string, x: number, col: string) => <div style={{ position: "absolute", left: x, top: y, width: chipW, height: height * 0.12,
          background: c.paper, border: `${u * 0.005}px solid ${col}`, borderRadius: u * 0.02, display: "flex", alignItems: "center", justifyContent: "center",
          fontWeight: 800, fontSize: u * 0.032, color: c.fg, textAlign: "center", padding: `0 ${u * 0.015}px`, boxSizing: "border-box",
          boxShadow: `${u * 0.008}px ${u * 0.008}px 0 ${col}`, opacity: s, transform: `scale(${s})` }}>{txt}</div>;
        const gapX = width * 0.04 + chipW, mid = gapX + width * 0.045;
        return <React.Fragment key={i}>
          {chip(l.a, width * 0.04 - (1 - join) * width * 0.03, c.fg)}
          <div style={{ position: "absolute", left: mid - u * 0.04, top: y + height * 0.06 - u * 0.04, opacity: s }}>
            <Icons.Link2 size={u * 0.08} color={ok > 0.5 ? c.accent : c.muted} strokeWidth={2.6} /></div>
          {chip(l.b, gapX + width * 0.09 + (1 - join) * width * 0.03, c.accent3)}
          <div style={{ position: "absolute", left: gapX + width * 0.1 + chipW, top: y + height * 0.06 - u * 0.045, width: u * 0.09, height: u * 0.09,
            borderRadius: "50%", background: c.accent, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${ok})` }}>
            <Icons.Check size={u * 0.06} color="#FFFFFF" strokeWidth={3.5} /></div>
        </React.Fragment>;
      })}
      {footer && <div style={{ position: "absolute", left: width * 0.04, top: height * 0.8, fontSize: u * 0.028, fontWeight: 700, color: c.muted,
        opacity: interpolate(f, [D * 0.7, D * 0.7 + 10], [0, 1], clamp), maxWidth: width * 0.62 }}>{footer}</div>}
      {presenter && <Presenter src={presenter} env={voiceEnv} height={height * 0.62} style={{ right: width * 0.02 }} />}
    </AbsoluteFill>
  </Paper>;
};
