import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BaseProps, THEME } from "./theme";
import { Paper } from "./kit";
import { TypoText } from "./cinema";

const useTheme = (t?: Partial<typeof THEME>) => ({ ...THEME, ...(t || {}) });
// color strings below use theme keys only (brand-safe)

/** Kinetic typography: words pop in one by one, a highlighted keyword, slow push-in. */
export type KineticTitleProps = BaseProps & {
  kicker?: string;
  words: string[];
  highlight?: number[]; // indexes of words to colour with accent
};

export const KineticTitle: React.FC<KineticTitleProps> = ({ kicker, words, highlight = [], theme }) => {
  const f = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const c = useTheme(theme);
  const unit = Math.min(width, height);
  const push = interpolate(f, [0, durationInFrames], [1, 1.06]);
  const out = interpolate(f, [durationInFrames - 10, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <Paper c={c as any}><AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: (c as any).transition && (c as any).transition !== "none" ? 1 : out }}>
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(circle at 30% 20%, ${c.accent}22, transparent 55%)` }} />
      <div style={{ transform: `scale(${(c as any).camera ? 1 : push})`, width: "84%", textAlign: "center" }}>
        {kicker && (
          <div style={{ color: c.accent, fontSize: unit * 0.032, fontWeight: 700, letterSpacing: 4, marginBottom: unit * 0.03,
            opacity: interpolate(f, [0, 12], [0, 1], { extrapolateRight: "clamp" }) }}>
            {kicker.toUpperCase()}
          </div>
        )}
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: `${unit * 0.012}px ${unit * 0.025}px` }}>
          {words.map((w, i) => {
            const typo = (c as any).typo;
            if (typo && typo !== "pop") return <span key={i} style={{ color: highlight.includes(i) ? c.accent2 : c.fg, fontWeight: 800, fontSize: unit * 0.09, lineHeight: 1.15, display: "inline-block" }}>
              <TypoText text={w} mode={typo} delay={6 + i * 5} /></span>;
            const s = spring({ frame: f - 6 - i * 5, fps, config: { damping: 14, mass: 0.6 } });
            // nén/giãn theo nhịp bật (squash & stretch) — tắt dần trong ~0,6 s
            const tt = Math.max(0, f - 6 - i * 5) / fps;
            const q = tt > 0 ? 0.16 * Math.exp(-5.5 * tt) * Math.sin(2 * Math.PI * 1.6 * tt + 0.6) : 0;
            const sc = 0.8 + 0.2 * s;
            return (
              <span key={i} style={{
                color: highlight.includes(i) ? c.accent2 : c.fg, fontWeight: 800, fontSize: unit * 0.09, lineHeight: 1.15,
                display: "inline-block", opacity: Math.min(1, s), transformOrigin: "50% 80%",
                transform: `translateY(${(1 - s) * 40}px) scale(${sc * (1 - q)}, ${sc * (1 + q)})`,
              }}>{w}</span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill></Paper>
  );
};

/** Big number counts up with a label — for statistics, results, before/after. */
export type StatRevealProps = BaseProps & { value: number; prefix?: string; suffix?: string; label: string; decimals?: number };

export const StatReveal: React.FC<StatRevealProps> = ({ value, prefix = "", suffix = "", label, decimals = 0, theme }) => {
  const f = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const c = useTheme(theme);
  const unit = Math.min(width, height);
  const p = interpolate(f, [5, fps * 1.6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const ring = interpolate(f, [0, fps * 1.8], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.quad) });
  const r = unit * 0.38;
  const C = 2 * Math.PI * r;
  const tall = height > width; // leave the lower third free for captions on vertical video
  return (
    <AbsoluteFill style={{ background: c.bg, fontFamily: c.font, justifyContent: "center", alignItems: "center",
      paddingBottom: tall ? height * 0.25 : height * 0.06 }}>
      <svg width={r * 2.4} height={r * 2.4} style={{ position: "absolute" }}>
        <circle cx={r * 1.2} cy={r * 1.2} r={r} stroke={`${c.muted}33`} strokeWidth={unit * 0.02} fill="none" />
        <circle cx={r * 1.2} cy={r * 1.2} r={r} stroke={c.accent} strokeWidth={unit * 0.02} fill="none"
          strokeDasharray={C} strokeDashoffset={C * (1 - ring)} strokeLinecap="round" transform={`rotate(-90 ${r * 1.2} ${r * 1.2})`} />
      </svg>
      <div style={{ textAlign: "center" }}>
        <div style={{ color: c.fg, fontSize: unit * 0.12, fontWeight: 800, lineHeight: 1.1 }}>
          {prefix}{(value * p).toLocaleString("vi-VN", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}{suffix}
        </div>
        <div style={{ color: c.muted, fontSize: unit * 0.035, fontWeight: 500, maxWidth: r * 1.7, margin: "0 auto",
          opacity: interpolate(f, [fps, fps * 1.5], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
          {label}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** Lower-third name tag over a background colour (use on top of footage via ffmpeg overlay, or standalone). */
export type LowerThirdProps = BaseProps & { name: string; role?: string; transparent?: boolean };

export const LowerThird: React.FC<LowerThirdProps> = ({ name, role, transparent, theme }) => {
  const f = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const c = useTheme(theme);
  const unit = Math.min(width, height);
  const inS = spring({ frame: f, fps, config: { damping: 18 } });
  const outS = spring({ frame: f - (durationInFrames - 15), fps, config: { damping: 18 } });
  const x = (1 - inS + outS) * -width * 0.5;
  return (
    <AbsoluteFill style={{ background: transparent ? "transparent" : c.bg, fontFamily: c.font }}>
      <div style={{ position: "absolute", left: width * 0.06, bottom: height * 0.12, transform: `translateX(${x}px)` }}>
        <div style={{ background: c.accent, height: unit * 0.008, width: unit * 0.12, marginBottom: unit * 0.015 }} />
        <div style={{ background: "rgba(15,23,42,0.85)", padding: `${unit * 0.015}px ${unit * 0.03}px`, borderRadius: 8 }}>
          <div style={{ color: c.fg, fontSize: unit * 0.05, fontWeight: 700 }}>{name}</div>
          {role && <div style={{ color: c.muted, fontSize: unit * 0.03 }}>{role}</div>}
        </div>
      </div>
    </AbsoluteFill>
  );
};
