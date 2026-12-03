/** PuzzleGap — "knowledge is a jigsaw; the research gap is the missing piece".
 *  props:
 *    phase: "build" | "spot" | "fill"
 *      build : pieces fly in one by one (each = one study), the empty slot appears last
 *      spot  : a magnifier searches, the camera pushes into the hole, a "?" and the label pop
 *      fill  : "your study" piece drops into the hole, sparkle burst, the picture is complete
 *    pieces?: string[]   labels on the pieces (cols*rows - 1 used), short words
 *    missing?: number    index of the empty slot (default 4 = centre)
 *    label?: string      sticker under the board (spot/fill), e.g. "Research gap"
 *    fillLabel?: string  label on the new piece (fill)
 *    presenter?: string  mascot image (talks with voiceEnv)
 *  Colours: brand theme roles only.
 */
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BaseProps, useThemeOf } from "./theme";
import { clamp, Paper, Presenter, Sticker } from "./kit";

type Edge = 0 | 1 | -1;
const rnd = (s: number) => { const x = Math.sin(s * 91.345 + 12.9) * 43758.5453; return x - Math.floor(x); };

function piecePath(x: number, y: number, s: number, e: [Edge, Edge, Edge, Edge]) {
  // clockwise: top (normal up), right (normal right), bottom (normal down), left (normal left)
  const seg = (x0: number, y0: number, x1: number, y1: number, nx: number, ny: number, t: Edge) => {
    if (!t) return `L${x1} ${y1}`;
    const dx = x1 - x0, dy = y1 - y0, h = s * 0.26 * t;
    const ax = x0 + dx * 0.36, ay = y0 + dy * 0.36, bx = x0 + dx * 0.64, by = y0 + dy * 0.64;
    return `L${ax} ${ay}C${ax + nx * h * 1.35 - dx * 0.12} ${ay + ny * h * 1.35 - dy * 0.12} ${bx + nx * h * 1.35 + dx * 0.12} ${by + ny * h * 1.35 + dy * 0.12} ${bx} ${by}L${x1} ${y1}`;
  };
  return `M${x} ${y}` + seg(x, y, x + s, y, 0, -1, e[0]) + seg(x + s, y, x + s, y + s, 1, 0, e[1])
    + seg(x + s, y + s, x, y + s, 0, 1, e[2]) + seg(x, y + s, x, y, -1, 0, e[3]) + "Z";
}

export type PuzzleGapProps = BaseProps & {
  phase?: "build" | "spot" | "fill"; pieces?: string[]; missing?: number; label?: string; fillLabel?: string; cols?: number; rows?: number;
};

export const PuzzleGap: React.FC<PuzzleGapProps> = ({ phase = "build", pieces = [], missing = 4, label, fillLabel, cols = 3, rows = 3, theme, presenter, voiceEnv }) => {
  const c = useThemeOf(theme);
  const f = useCurrentFrame();
  const { width, height, fps, durationInFrames: D } = useVideoConfig();
  const tall = height > width;
  const board = tall ? Math.min(width * 0.82, height * 0.42) : Math.min(height * 0.62, width * 0.42);
  const s = board / cols;
  const bx = tall ? (width - board) / 2 : width * 0.5 - board / 2 + (presenter ? width * 0.08 : 0);
  const by = tall ? height * 0.17 : height * 0.14;
  const edgeR = (r: number, k: number): Edge => (k >= cols - 1 ? 0 : (r + k) % 2 ? 1 : -1);
  const edgeB = (r: number, k: number): Edge => (r >= rows - 1 ? 0 : (r + k) % 2 ? -1 : 1);
  const edges = (r: number, k: number): [Edge, Edge, Edge, Edge] =>
    [r ? (-edgeB(r - 1, k) as Edge) : 0, edgeR(r, k), edgeB(r, k), k ? (-edgeR(r, k - 1) as Edge) : 0];
  const fills = [c.highlight, c.bg_alt, (c as any).bg_warm_alt || c.bg_alt, (c as any).bg_warm || c.highlight];
  const n = cols * rows;
  const order = Array.from({ length: n }, (_, i) => i).filter((i) => i !== missing);
  const mr = Math.floor(missing / cols), mc = missing % cols;
  const hx = bx + (mc + 0.5) * s, hy = by + (mr + 0.5) * s;

  // camera push into the hole (spot) / settle (fill)
  const push = phase === "spot" ? interpolate(f, [D * 0.28, D * 0.55], [1, 1.1], clamp) : phase === "fill" ? interpolate(f, [0, D * 0.3], [1.08, 1], clamp) : 1;
  const ox = (width / 2 - hx) * (push - 1) * 0.9, oy = (height * 0.38 - hy) * (push - 1) * 0.9;

  const placed = (idx: number) => {
    if (phase !== "build") return 1;
    const k = order.indexOf(idx);
    const t0 = 6 + k * ((D * 0.62) / order.length);
    return spring({ frame: f - t0, fps, config: { damping: 13, mass: 0.7 } });
  };
  const holeIn = phase === "build" ? interpolate(f, [D * 0.7, D * 0.8], [0, 1], clamp) : 1;
  const pulse = 0.5 + 0.5 * Math.sin(f / 5);
  const dropT = phase === "fill" ? spring({ frame: f - D * 0.42, fps, config: { damping: 11, mass: 0.9 } }) : 0;
  const landed = phase === "fill" && f > D * 0.42 + 8;
  const burst = phase === "fill" ? interpolate(f, [D * 0.42 + 6, D * 0.42 + 22], [0, 1], clamp) : 0;
  const glassT = phase === "spot" ? interpolate(f, [4, D * 0.3], [0, 1], clamp) : 0;
  const qPop = phase === "spot" ? spring({ frame: f - D * 0.42, fps, config: { damping: 9 } }) : phase === "fill" ? Math.max(0, 1 - dropT * 1.5) : 0;
  const lab = label && (phase === "spot" ? spring({ frame: f - D * 0.55, fps, config: { damping: 12 } }) : phase === "fill" ? spring({ frame: f - D * 0.55, fps, config: { damping: 12 } }) : 0);
  const sw = Math.max(3, s * 0.035);
  const fs = s * 0.125;

  return (
    <Paper c={c}>
      <AbsoluteFill style={{ transform: `translate(${ox}px, ${oy}px) scale(${push})`, transformOrigin: `${hx}px ${hy}px` }}>
        <svg width={width} height={height} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          {/* board shadow + hole */}
          <rect x={bx + s * 0.06} y={by + s * 0.08} width={board} height={board} rx={s * 0.06} fill={c.fg} opacity={0.08} />
          {holeIn > 0 && !landed && <g opacity={holeIn}>
            <path d={piecePath(bx + mc * s, by + mr * s, s, edges(mr, mc))} fill={c.accent} opacity={0.1 + 0.18 * pulse} />
            <path d={piecePath(bx + mc * s, by + mr * s, s, edges(mr, mc))} fill="none" stroke={c.accent} strokeWidth={sw} strokeDasharray={`${sw * 3} ${sw * 2.2}`} strokeDashoffset={-f * 1.5} />
          </g>}
          {order.map((idx, k) => {
            const r = Math.floor(idx / cols), col = idx % cols, p = placed(idx);
            const dx = (rnd(idx + 1) - 0.5) * width * 1.2, dy = (rnd(idx + 7) < 0.5 ? -1 : 1) * height * 0.5, rot = (rnd(idx + 3) - 0.5) * 80;
            const bounce = landed ? Math.sin(Math.max(0, f - D * 0.42 - 8 - k * 1.5) / 3) * Math.exp(-Math.max(0, f - D * 0.42 - 8 - k * 1.5) / 8) * s * 0.05 : 0;
            const tx = (1 - p) * dx, ty = (1 - p) * dy - bounce, cx = bx + (col + 0.5) * s, cy = by + (r + 0.5) * s;
            const txt = pieces[k] || "";
            return <g key={idx} transform={`translate(${tx} ${ty}) rotate(${(1 - p) * rot} ${cx} ${cy})`} opacity={Math.min(1, p * 1.4)}>
              <path d={piecePath(bx + col * s, by + r * s, s, edges(r, col))} fill={fills[(r + col) % fills.length]} stroke={c.fg} strokeWidth={sw} strokeLinejoin="round" />
              {txt && <text x={cx} y={cy + fs * 0.35} textAnchor="middle" fontFamily={c.font} fontWeight={800} fontSize={fs} fill={c.fg}>{txt}</text>}
            </g>;
          })}
          {/* the new piece (fill) */}
          {phase === "fill" && <g transform={`translate(0 ${(1 - dropT) * -height * 0.6}) rotate(${(1 - dropT) * -25} ${hx} ${hy}) scale(1)`}>
            <path d={piecePath(bx + mc * s, by + mr * s, s, edges(mr, mc))} fill={c.accent} stroke={c.fg} strokeWidth={sw} strokeLinejoin="round" />
            {fillLabel && <foreignObject x={bx + mc * s + s * 0.16} y={by + mr * s + s * 0.2} width={s * 0.68} height={s * 0.6}>
              <div style={{ fontFamily: c.font, fontWeight: 900, fontSize: fs * 0.9, color: "#FFFFFF", textAlign: "center", lineHeight: 1.1, display: "flex", alignItems: "center", justifyContent: "center", height: "100%" }}>{fillLabel}</div>
            </foreignObject>}
          </g>}
          {/* sparkle burst */}
          {burst > 0 && burst < 1 && Array.from({ length: 12 }, (_, i) => {
            const a = (i / 12) * Math.PI * 2, r0 = s * 0.55 + burst * s * 0.5, r1 = r0 + s * 0.22 * (1 - burst);
            return <path key={i} d={`M${hx + Math.cos(a) * r0} ${hy + Math.sin(a) * r0}L${hx + Math.cos(a) * r1} ${hy + Math.sin(a) * r1}`}
              stroke={[c.accent2, c.accent, (c as any).accent3 || c.fg][i % 3]} strokeWidth={sw * 1.4} strokeLinecap="round" opacity={1 - burst} />;
          })}
          {/* question mark */}
          {qPop > 0.01 && <text x={hx} y={hy + s * 0.2} textAnchor="middle" fontFamily={c.font} fontWeight={900} fontSize={s * 0.62} fill={c.accent}
            transform={`translate(${hx} ${hy}) scale(${qPop}) translate(${-hx} ${-hy})`}>?</text>}
          {/* magnifier */}
          {phase === "spot" && glassT < 1.01 && (() => {
            const path = [[bx - s * 0.2, by + board * 0.8], [bx + board * 0.85, by + board * 0.2], [hx, hy]];
            const seg = glassT < 0.5 ? 0 : 1, t = glassT < 0.5 ? glassT * 2 : (glassT - 0.5) * 2;
            const e = (k: number) => k * k * (3 - 2 * k);
            const gx = path[seg][0] + (path[seg + 1][0] - path[seg][0]) * e(t), gy = path[seg][1] + (path[seg + 1][1] - path[seg][1]) * e(t);
            const fade = interpolate(f, [D * 0.4, D * 0.5], [1, 0], clamp), R = s * 0.42;
            return <g opacity={fade}><circle cx={gx} cy={gy} r={R} fill={c.paper} fillOpacity={0.25} stroke={c.fg} strokeWidth={sw * 1.6} />
              <path d={`M${gx + R * 0.72} ${gy + R * 0.72}L${gx + R * 1.5} ${gy + R * 1.5}`} stroke={c.fg} strokeWidth={sw * 3.2} strokeLinecap="round" /></g>;
          })()}
        </svg>
      </AbsoluteFill>
      {label && (lab as number) > 0.01 && <div style={{ position: "absolute", left: 0, right: 0, top: by + board + s * (tall ? 0.22 : 0.3), textAlign: "center", zIndex: 8,
        transform: `scale(${lab})`, transformOrigin: "center top" }}>
        <Sticker text={label} c={c} size={Math.min(width, height) * (tall ? 0.07 : 0.05)} variant={phase === "fill" ? "solid" : "marker"} />
      </div>}
      {presenter && <Presenter src={presenter} env={voiceEnv} height={height * (tall ? 0.2 : 0.55)} side={tall ? "right" : "left"}
        style={tall ? { bottom: height * 0.1 } : {}} />}
    </Paper>
  );
};
