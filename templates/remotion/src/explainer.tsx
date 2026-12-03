/** "Paper explainer" compositions — the B-roll graphics of a talking-head explainer video.
 *  All colours come from props.theme (the brand kit). All animation is driven by useCurrentFrame(). */
import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import * as Icons from "lucide-react";
import { BaseProps, useThemeOf } from "./theme";
import { Character, clamp, DrawnArrow, Highlight, Logo, Paper, Presenter, Sticker, stagger, useExit, usePop } from "./kit";

const useUnit = () => {
  const { width, height } = useVideoConfig();
  return { width, height, u: Math.min(width, height), tall: height > width };
};

const Title: React.FC<{ text?: string; c: any; u: number }> = ({ text, c, u }) =>
  text ? <div style={{ position: "absolute", top: u * 0.06, left: 0, right: 0, textAlign: "center" }}>
    <Sticker text={text} c={c} size={u * 0.05} variant="marker" /></div> : null;

/* ---------- 1. Section / question card ---------- */
export type SectionCardProps = BaseProps & { text: string; kicker?: string; mascot?: string; mascotSide?: "left" | "right"; badge?: string };
export const SectionCard: React.FC<SectionCardProps> = ({ text, kicker, mascot, mascotSide = "right", theme, logo, badge, voiceEnv }) => {
  const c = useThemeOf(theme); const { u, width, height, tall } = useUnit(); const exit = useExit();
  return (
    <Paper c={c} grid>
      <AbsoluteFill style={{ opacity: exit, justifyContent: "center", alignItems: "center", flexDirection: "column", gap: u * 0.03,
        paddingBottom: tall ? height * 0.3 : 0,
        ...(mascot && !tall ? { [mascotSide === "right" ? "paddingRight" : "paddingLeft"]: width * 0.36 } : {}) }}>
        {kicker && <div style={{ color: c.accent, fontWeight: 800, fontSize: u * 0.035, letterSpacing: 3, opacity: usePop(2) }}>{kicker.toUpperCase()}</div>}
        <div style={{ maxWidth: mascot && !tall ? width * 0.55 : width * 0.8 }}><Sticker text={text} c={c} size={u * 0.075} delay={4} /></div>
      </AbsoluteFill>
      {badge && (() => { const b = usePop(16, 8); return <div style={{ position: "absolute", left: tall ? width * 0.62 : width * 0.53, top: height * (tall ? 0.12 : 0.1),
        width: u * 0.2, height: u * 0.2, borderRadius: "50%", border: `${u * 0.008}px dashed ${c.accent}`, color: c.accent, display: "flex", alignItems: "center",
        justifyContent: "center", fontWeight: 900, fontSize: u * 0.045, textAlign: "center", lineHeight: 1, background: c.paper,
        transform: `rotate(${-12 + (1 - b) * 40}deg) scale(${b * 1})`, opacity: b, zIndex: 8 }}>{badge}</div>; })()}
      {mascot && (voiceEnv ? <Presenter src={mascot} env={voiceEnv} height={height * (tall ? 0.28 : 0.66)} side={mascotSide} style={{ [mascotSide]: width * 0.04 }} />
        : <div style={{ position: "absolute", bottom: 0, [mascotSide]: width * 0.04 } as React.CSSProperties}>
        <Character src={mascot} height={height * (tall ? 0.28 : 0.62)} delay={10} from={mascotSide} /></div>)}
    </Paper>
  );
};

/* ---------- 2. Mascot says (speech bubble) ---------- */
export type MascotSayProps = BaseProps & { text: string; mascot: string; side?: "left" | "right"; emphasis?: string };
export const MascotSay: React.FC<MascotSayProps> = ({ text, mascot, side = "right", emphasis, theme, voiceEnv }) => {
  const c = useThemeOf(theme); const { u, width, height, tall } = useUnit(); const exit = useExit();
  const s = usePop(12, 13);
  const bubbleW = tall ? width * 0.82 : width * 0.5;
  const parts = emphasis ? text.split(emphasis) : [text];
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        {voiceEnv ? <Presenter src={mascot} env={voiceEnv} height={height * (tall ? 0.3 : 0.8)} side={side} style={{ [side]: width * 0.06 }} />
        : <div style={{ position: "absolute", bottom: 0, [side]: width * 0.05 } as React.CSSProperties}>
          <Character src={mascot} height={height * (tall ? 0.3 : 0.78)} from={side} />
        </div>}
        <div style={{ position: "absolute", top: tall ? height * 0.14 : height * 0.18, [side === "left" ? "right" : "left"]: width * 0.06,
          width: bubbleW, transform: `scale(${s})`, transformOrigin: side === "left" ? "bottom left" : "bottom right", opacity: s } as React.CSSProperties}>
          <div style={{ background: c.paper, border: `${u * 0.006}px solid ${c.fg}`, borderRadius: u * 0.04, padding: u * 0.045,
            boxShadow: `${u * 0.012}px ${u * 0.012}px 0 ${c.fg}`, fontSize: u * 0.052, fontWeight: 800, color: c.fg, lineHeight: 1.3 }}>
            {parts.length > 1 ? <>{parts[0]}<Highlight text={emphasis!} c={c} size={u * 0.052} delay={24} />{parts[1]}</> : text}
          </div>
        </div>
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 3. Bar chart ---------- */
export type BarsProps = BaseProps & { title?: string; labels: string[]; values: number[]; unit?: string; highlight?: number; note?: string };
export const Bars: React.FC<BarsProps> = ({ title, labels, values, unit = "", highlight, note, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useUnit(); const exit = useExit();
  const max = Math.max(...values); const hi = highlight ?? values.indexOf(max);
  const areaH = height * 0.46, n = values.length, gap = width * 0.7 / n;
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        <div style={{ position: "absolute", left: width * 0.15, right: width * 0.15, bottom: height * 0.26, height: areaH, display: "flex",
          alignItems: "flex-end", justifyContent: "space-around", borderBottom: `${u * 0.005}px solid ${c.fg}` }}>
          {values.map((v, i) => {
            const p = interpolate(f, [8 + i * 4, 30 + i * 4], [0, 1], { ...clamp, easing: (t) => 1 - Math.pow(1 - t, 3) });
            const isHi = i === hi;
            return (
              <div key={i} style={{ width: gap * 0.55, display: "flex", flexDirection: "column", alignItems: "center" }}>
                <div style={{ fontWeight: 900, fontSize: u * 0.032, color: isHi ? c.accent : c.fg, opacity: p, marginBottom: u * 0.01 }}>
                  {(v * p).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}{unit}</div>
                <div style={{ height: areaH * 0.85 * (v / max) * p, width: "100%", background: isHi ? c.accent : c.fg,
                  borderRadius: `${u * 0.01}px ${u * 0.01}px 0 0` }} />
                <div style={{ position: "absolute", bottom: -u * 0.06, fontSize: u * 0.028, fontWeight: 700, color: c.muted }}>{labels[i]}</div>
              </div>
            );
          })}
        </div>
        {note && <div style={{ position: "absolute", bottom: height * 0.13, width: "100%", textAlign: "center", fontSize: u * 0.03,
          color: c.muted, fontWeight: 600, opacity: interpolate(f, [40, 50], [0, 1], clamp) }}>{note}</div>}
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 4. Donut / pie with call-out ---------- */
export type DonutProps = BaseProps & { title?: string; labels: string[]; values: number[]; callout?: number; calloutText?: string };
export const Donut: React.FC<DonutProps> = ({ title, labels, values, callout = 0, calloutText, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height, tall } = useUnit(); const exit = useExit();
  const total = values.reduce((a, b) => a + b, 0);
  const R = u * 0.26, cx = tall ? width / 2 : width * 0.36, cy = tall ? height * 0.42 : height * 0.55, sw = R * 0.55;
  const sweep = interpolate(f, [6, 36], [0, 1], { ...clamp, easing: (t) => 1 - Math.pow(1 - t, 2) });
  let acc = 0;
  const C = 2 * Math.PI * R;
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        <svg width={width} height={height} style={{ position: "absolute" }}>
          {values.map((v, i) => {
            const frac = v / total; const start = acc; acc += frac;
            const seg = Math.max(0, Math.min(frac, sweep - start));
            const col = c.series[i % c.series.length];
            return <circle key={i} cx={cx} cy={cy} r={R} fill="none" stroke={col} strokeWidth={i === callout ? sw * 1.12 : sw}
              strokeDasharray={`${seg * C} ${C}`} strokeDashoffset={-start * C} transform={`rotate(-90 ${cx} ${cy})`} />;
          })}
        </svg>
        {(() => { let a2 = 0; return values.map((v, i) => {
          const mid = (a2 + v / total / 2) * 2 * Math.PI - Math.PI / 2; a2 += v / total;
          const op = interpolate(f, [30 + i * 3, 38 + i * 3], [0, 1], clamp);
          return <div key={i} style={{ position: "absolute", left: cx + Math.cos(mid) * R - u * 0.1, top: cy + Math.sin(mid) * R - u * 0.04,
            width: u * 0.2, textAlign: "center", opacity: op, color: "#FFFFFF", fontWeight: 900, fontSize: u * 0.036, lineHeight: 1.1,
            textShadow: "0 1px 4px rgba(0,0,0,.35)" }}>{Math.round((v / total) * 100)}%<div style={{ fontSize: u * 0.02, fontWeight: 700 }}>{labels[i]}</div></div>;
        }); })()}
        {calloutText && !tall && <>
          <DrawnArrow x1={cx + R * 1.2} y1={cy - R * 0.2} x2={width * 0.66} y2={cy - R * 0.15} color={c.fg} width={u * 0.006} delay={44} />
          <div style={{ position: "absolute", left: width * 0.67, top: cy - R * 0.35, opacity: interpolate(f, [56, 62], [0, 1], clamp) }}>
            <Highlight text={calloutText} c={c} size={u * 0.048} delay={56} /></div></>}
        {calloutText && tall && <div style={{ position: "absolute", top: cy + R * 1.45, width: "100%", textAlign: "center" }}>
          <Highlight text={calloutText} c={c} size={u * 0.06} delay={44} /></div>}
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 5. Line chart with event markers ---------- */
export type LinesProps = BaseProps & { title?: string; x: string[]; series: { name: string; values: number[] }[];
  events?: { at: number; label: string }[]; yMin?: number; yMax?: number };
export const Lines: React.FC<LinesProps> = ({ title, x, series, events = [], yMin, yMax, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useUnit(); const exit = useExit();
  const all = series.flatMap((s) => s.values); const lo = yMin ?? Math.min(...all); const hi = yMax ?? Math.max(...all);
  const L = width * 0.12, R = width * 0.88, T = height * 0.24, B = height * 0.7;
  const X = (i: number) => L + (i / (x.length - 1)) * (R - L); const Y = (v: number) => B - ((v - lo) / (hi - lo || 1)) * (B - T);
  const draw = interpolate(f, [10, 55], [0, 1], clamp);
  const lineCols = [c.fg, c.accent3, c.accent2, c.accent];
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        <svg width={width} height={height} style={{ position: "absolute" }}>
          <line x1={L} y1={B} x2={R} y2={B} stroke={c.fg} strokeWidth={u * 0.004} />
          <line x1={L} y1={T} x2={L} y2={B} stroke={c.fg} strokeWidth={u * 0.004} />
          {x.map((lab, i) => <text key={i} x={X(i)} y={B + u * 0.045} fontSize={u * 0.026} fill={c.muted} fontWeight={700} textAnchor="middle" fontFamily={c.font}>{lab}</text>)}
          {events.map((e, i) => { const op = interpolate(f, [20 + i * 10, 30 + i * 10], [0, 1], clamp); return (
            <g key={i} opacity={op}><line x1={X(e.at)} y1={T - u * 0.02} x2={X(e.at)} y2={B} stroke={c.accent} strokeWidth={u * 0.004} strokeDasharray={`${u * 0.015} ${u * 0.01}`} />
              <text x={X(e.at)} y={T - u * 0.035} fontSize={u * 0.028} fill={c.accent} fontWeight={800} textAnchor="middle" fontFamily={c.font}>{e.label}</text></g>); })}
          {series.map((s, k) => {
            const pts = s.values.map((v, i) => [X(i), Y(v)]);
            const d = pts.map((p, i) => { if (!i) return `M ${p[0]} ${p[1]}`; const p0 = pts[i - 2] || pts[i - 1], p1 = pts[i - 1], p3 = pts[i + 1] || p;
              const c1 = [p1[0] + (p[0] - p0[0]) / 6, p1[1] + (p[1] - p0[1]) / 6], c2 = [p[0] - (p3[0] - p1[0]) / 6, p[1] - (p3[1] - p1[1]) / 6];
              return `C ${c1[0]} ${c1[1]} ${c2[0]} ${c2[1]} ${p[0]} ${p[1]}`; }).join(" ");
            return <path key={k} d={d} fill="none" stroke={lineCols[k % lineCols.length]} strokeWidth={u * 0.009} strokeLinecap="round"
              strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />;
          })}
        </svg>
        <div style={{ position: "absolute", bottom: height * 0.14, width: "100%", display: "flex", justifyContent: "center", gap: u * 0.05 }}>
          {series.map((s, k) => <div key={k} style={{ display: "flex", alignItems: "center", gap: u * 0.012, fontSize: u * 0.03, fontWeight: 800, color: c.fg }}>
            <span style={{ width: u * 0.025, height: u * 0.025, borderRadius: "50%", background: lineCols[k % lineCols.length] }} />{s.name}</div>)}
        </div>
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 6. Equation made of coloured term blocks ---------- */
export type TermEquationProps = BaseProps & { title?: string; terms: (string | { op: string })[]; note?: string };
export const TermEquation: React.FC<TermEquationProps> = ({ title, terms, note, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useUnit();
  const { durationInFrames: D } = useVideoConfig(); const exit = useExit();
  const blocks = c.series; let bi = 0;
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        <div style={{ position: "absolute", top: height * 0.35, left: width * 0.05, right: width * 0.05, display: "flex", flexWrap: "wrap",
          justifyContent: "center", alignItems: "center", gap: u * 0.02 }}>
          {terms.map((t, i) => {
            const s = usePop(stagger(i, terms.length, D), 12);
            if (typeof t !== "string") return <div key={i} style={{ fontSize: u * 0.09, fontWeight: 900, color: c.fg, opacity: s }}>{t.op}</div>;
            const col = blocks[bi++ % blocks.length];
            return <div key={i} style={{ background: col, color: "#FFFFFF", fontWeight: 800, fontSize: u * 0.052, padding: `${u * 0.025}px ${u * 0.035}px`,
              borderRadius: u * 0.015, textAlign: "center", lineHeight: 1.2, transform: `scale(${s}) rotate(${(1 - s) * 8}deg)`, maxWidth: width * 0.26 }}>{t}</div>;
          })}
        </div>
        {note && <div style={{ position: "absolute", bottom: height * 0.2, width: "100%", textAlign: "center", fontSize: u * 0.032, color: c.muted,
          fontWeight: 600, opacity: interpolate(f, [D * 0.6, D * 0.6 + 10], [0, 1], clamp) }}>{note}</div>}
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 7. Quote card with cut-out portrait ---------- */
export type QuoteCardProps = BaseProps & { quote: string; name: string; role?: string; photo?: string; grayscale?: boolean; emphasis?: string };
export const QuoteCard: React.FC<QuoteCardProps> = ({ quote, name, role, photo, grayscale = true, emphasis, theme }) => {
  const c = useThemeOf(theme); const { u, width, height, tall } = useUnit(); const exit = useExit();
  const tag = usePop(14);
  const parts = emphasis ? quote.split(emphasis) : [quote];
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        {photo && <div style={{ position: "absolute", bottom: 0, left: tall ? width * 0.1 : width * 0.06 }}>
          <Character src={photo} height={height * (tall ? 0.45 : 0.82)} from="left" bob={false}
            style={{ filter: grayscale ? "grayscale(1) contrast(1.1)" : undefined }} />
          <div style={{ position: "absolute", bottom: height * 0.06, left: 0, background: c.fg, color: c.paper, fontWeight: 800,
            fontSize: u * 0.03, padding: `${u * 0.01}px ${u * 0.025}px`, transform: `translateX(${(1 - tag) * -40}px)`, opacity: tag }}>
            {name}{role && <div style={{ fontSize: u * 0.02, fontWeight: 600 }}>{role}</div>}</div>
        </div>}
        <div style={{ position: "absolute", top: tall ? height * 0.12 : height * 0.22, right: photo ? width * 0.07 : width * 0.15, width: tall ? width * 0.86 : photo ? width * 0.5 : width * 0.7,
          fontSize: u * 0.058, fontWeight: 800, color: c.fg, lineHeight: 1.3, opacity: usePop(6) }}>
          <span style={{ color: c.accent, fontSize: u * 0.12, lineHeight: 0 }}>“</span>
          {parts.length > 1 ? <>{parts[0]}<Highlight text={emphasis!} c={c} size={u * 0.058} delay={22} />{parts[1]}</> : quote}”
          {!photo && <div style={{ marginTop: u * 0.04, fontSize: u * 0.032, color: c.accent, fontWeight: 800, opacity: tag }}>— {name}{role ? `, ${role}` : ""}</div>}
        </div>
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 8. Icon cards (2–4 key points) ---------- */
export type IconCardsProps = BaseProps & { title?: string; items: { icon: string; label: string; sub?: string }[] };
export const IconCards: React.FC<IconCardsProps> = ({ title, items, theme }) => {
  const c = useThemeOf(theme); const { u, width, height, tall } = useUnit(); const exit = useExit();
  const { durationInFrames: D } = useVideoConfig();
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        <div style={{ position: "absolute", top: tall ? height * 0.18 : height * 0.3, left: width * 0.06, right: width * 0.06, display: "flex",
          flexDirection: tall ? "column" : "row", gap: u * 0.035, justifyContent: "center" }}>
          {items.map((it, i) => {
            const s = usePop(stagger(i, items.length, D), 12);
            const Ico = (Icons as any)[it.icon] || Icons.Sparkles;
            const col = c.series[i % c.series.length];
            return <div key={i} style={{ flex: 1, maxWidth: tall ? undefined : width * 0.26, background: c.paper, borderRadius: u * 0.03,
              border: `${u * 0.005}px solid ${col}`, boxShadow: `${u * 0.012}px ${u * 0.012}px 0 ${col}`, padding: u * 0.035,
              transform: `translateY(${(1 - s) * 60}px)`, opacity: s, display: "flex", flexDirection: tall ? "row" : "column", alignItems: "center",
              gap: u * 0.025, textAlign: tall ? "left" : "center" }}>
              <div style={{ background: col, borderRadius: "50%", width: u * 0.13, height: u * 0.13, display: "flex", alignItems: "center",
                justifyContent: "center", flexShrink: 0 }}><Ico size={u * 0.075} color="#FFFFFF" strokeWidth={2.2} /></div>
              <div><div style={{ fontWeight: 900, fontSize: u * 0.04, color: c.fg, lineHeight: 1.15 }}>{it.label}</div>
                {it.sub && <div style={{ fontWeight: 600, fontSize: u * 0.026, color: c.muted, marginTop: u * 0.01 }}>{it.sub}</div>}</div>
            </div>;
          })}
        </div>
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 9. Stat chips (count-up numbers, like a banner) ---------- */
export type StatChipsProps = BaseProps & { title?: string; stats: { value: number; prefix?: string; suffix?: string; label: string; decimals?: number }[]; mascot?: string };
export const StatChips: React.FC<StatChipsProps> = ({ title, stats, mascot, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height, tall } = useUnit(); const exit = useExit();
  const { durationInFrames: D, fps } = useVideoConfig();
  return (
    <Paper c={c} grid>
      <AbsoluteFill style={{ opacity: exit }}>
        <Title text={title} c={c} u={u} />
        {mascot && !tall && <div style={{ position: "absolute", bottom: 0, left: width * 0.05 }}><Character src={mascot} height={height * 0.72} from="left" /></div>}
        <div style={{ position: "absolute", top: height * 0.22, bottom: height * 0.08, right: width * (mascot || tall ? 0.06 : 0.18),
          left: tall ? width * 0.06 : mascot ? width * 0.42 : width * 0.18, display: "flex", flexDirection: "column", gap: u * 0.03, justifyContent: "center" }}>
          {stats.map((s, i) => {
            const d = stagger(i, stats.length, D, 6, 0.5); const p = usePop(d, 14);
            const cnt = interpolate(f, [d, d + fps], [0, s.value], { ...clamp, easing: (t) => 1 - Math.pow(1 - t, 3) });
            const col = c.series[i % c.series.length];
            return <div key={i} style={{ display: "flex", alignItems: "center", gap: u * 0.03, background: c.paper, borderLeft: `${u * 0.012}px solid ${col}`,
              borderRadius: u * 0.02, padding: `${u * 0.018}px ${u * 0.03}px`, transform: `translateX(${(1 - p) * 120}px)`, opacity: p }}>
              <div style={{ fontWeight: 900, fontSize: u * 0.075, color: col, minWidth: u * 0.32 }}>
                {s.prefix}{cnt.toLocaleString("vi-VN", { minimumFractionDigits: s.decimals || 0, maximumFractionDigits: s.decimals || 0 })}{s.suffix}</div>
              <div style={{ fontWeight: 700, fontSize: u * 0.036, color: c.fg, lineHeight: 1.25 }}>{s.label}</div>
            </div>;
          })}
        </div>
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 10. Image with marker call-out (screenshots, source documents, photos) ---------- */
export type ImageCalloutProps = BaseProps & { src: string; circle?: { x: number; y: number; r: number }; label?: string; source?: string };
export const ImageCallout: React.FC<ImageCalloutProps> = ({ src, circle, label, source, theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { u, width, height } = useUnit(); const exit = useExit();
  const zoom = interpolate(f, [0, 200], [1, 1.06]); const s = usePop(0, 16);
  const draw = interpolate(f, [18, 36], [0, 1], clamp);
  const W = width * 0.8, H = height * 0.72, X = (width - W) / 2, Yt = height * 0.08;
  return (
    <Paper c={c}>
      <AbsoluteFill style={{ opacity: exit }}>
        <div style={{ position: "absolute", left: X, top: Yt, width: W, height: H, overflow: "hidden", borderRadius: u * 0.02, background: c.paper,
          boxShadow: `0 ${u * 0.02}px ${u * 0.05}px rgba(0,0,0,.18)`, transform: `scale(${0.9 + 0.1 * s}) rotate(${(1 - s) * -2}deg)`, opacity: s }}>
          <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "contain", transform: `scale(${zoom})` }} />
        </div>
        {circle && <svg width={width} height={height} style={{ position: "absolute" }}>
          <ellipse cx={X + circle.x * W} cy={Yt + circle.y * H} rx={circle.r * W} ry={circle.r * W * 0.7} fill="none" stroke={c.accent}
            strokeWidth={u * 0.008} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} transform={`rotate(-4 ${X + circle.x * W} ${Yt + circle.y * H})`} /></svg>}
        {label && <div style={{ position: "absolute", left: X + (circle ? circle.x * W : W / 2), top: Yt + (circle ? (circle.y + circle.r) * H + u * 0.04 : H * 0.8),
          transform: "translateX(-50%)", opacity: draw }}><Sticker text={label} c={c} size={u * 0.04} delay={30} /></div>}
        {source && <div style={{ position: "absolute", bottom: height * 0.04, left: X, fontSize: u * 0.018, color: c.muted, fontWeight: 600 }}>Nguồn: {source}</div>}
      </AbsoluteFill>
    </Paper>
  );
};

/* ---------- 11. End card ---------- */
export type EndCardProps = BaseProps & { headline: string; cta?: string; contact?: string; mascot?: string };
export const EndCard: React.FC<EndCardProps> = ({ headline, cta, contact, mascot, logo, theme }) => {
  const c = useThemeOf(theme); const { u, width, height, tall } = useUnit();
  return (
    <Paper c={c} grid>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: tall ? "center" : "flex-start", paddingLeft: tall ? 0 : width * 0.08,
        flexDirection: "column", gap: u * 0.035, paddingBottom: tall ? height * 0.3 : 0 }}>
        <div style={{ opacity: usePop(0) }}><Logo src={logo} width={u * 0.42} /></div>
        <div style={{ maxWidth: tall ? width * 0.85 : width * 0.5 }}><Sticker text={headline} c={c} size={u * 0.055} delay={8} tilt={0} /></div>
        {cta && <div style={{ fontSize: u * 0.04, fontWeight: 800, color: c.accent, opacity: usePop(16), maxWidth: "86%", textAlign: tall ? "center" : "left", textWrap: "balance" } as React.CSSProperties}>{cta}</div>}
        {contact && <div style={{ fontSize: u * 0.026, fontWeight: 600, color: c.fg, border: `${u * 0.003}px solid ${c.fg}`, borderRadius: 999,
          padding: `${u * 0.012}px ${u * 0.03}px`, opacity: usePop(22) }}>{contact}</div>}
      </AbsoluteFill>
      {mascot && <div style={{ position: "absolute", bottom: 0, right: tall ? width * 0.2 : width * 0.08 }}>
        <Character src={mascot} height={height * (tall ? 0.28 : 0.8)} delay={6} from="right" /></div>}
    </Paper>
  );
};
