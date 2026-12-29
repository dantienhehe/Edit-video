/** UniScene: the real mascot acting (frames from vagent/uni) with cards, arrows, comic pops, effects and camera moves.
 *  Positions x,y are 0..1 of the frame; `at` arrives here in seconds (vagent/uni/scene.py resolves words and %). Docs: docs/UNI.md */
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { BaseProps, Theme, useThemeOf } from "./theme";
import { clamp, Paper } from "./kit";

type Role = "red" | "pink" | "orange" | "blue";
type Rig = { dir: string; ox: number; oy: number; w: number; h: number; frames: number[][] };
export type UniSceneProps = BaseProps & {
  title?: string; kicker?: string; color?: Role;
  cards?: { text: string; sub?: string; x: number; y: number; w?: number; color?: Role; at: number }[];
  arrows?: { from: number; to: number; at: number; color?: Role; width?: number; grow?: { at: number; width: number }[] }[];
  pops?: { text: string; x: number; y: number; at: number; dur?: number; color?: Role; size?: number; tilt?: number }[];
  fx?: { type: "burst" | "rays" | "confetti" | "hearts" | "shake" | "wind"; at: number; dur?: number }[];
  zoom?: { at: number; to: number; x?: number; y?: number }[];
  bigLogo?: boolean; rig?: Rig;
};
const INK = "#2B1A17"; // mascot line colour
const rnd = (n: number) => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };
const role = (c: Theme, r?: Role) => (r === "pink" ? c.accent : r === "orange" ? c.accent2 : r === "blue" ? c.accent3 : c.fg);

export const UniScene: React.FC<UniSceneProps> = ({ theme, title, kicker, color, cards = [], arrows = [], pops = [], fx = [], zoom = [], bigLogo, logo, rig }) => {
  const c = useThemeOf(theme), f = useCurrentFrame(), { width: W, height: H, fps } = useVideoConfig(); const s = f / fps, u = Math.min(W, H) / 1080;
  const pop = (at: number, damping = 10) => Math.max(0, spring({ frame: f - at * fps, fps, config: { damping, mass: 0.6, stiffness: 170 } }));
  const F = rig ? Math.min(f, rig.frames.length - 1) : 0; const [ux, uy, us, sx, sy, hop] = rig ? rig.frames[F] : [W / 2, H * 0.7, 1, 1, 1, 0];
  const on = (type: string) => fx.filter((x) => x.type === type && s >= x.at && s < x.at + (x.dur ?? (type === "burst" ? 0.5 : type === "shake" ? 0.3 : 1.6)));
  const face = [ux, uy - 850 * us * 0.62]; // roughly the middle of her face
  let z = 1, zx = W / 2, zy = H / 2; for (const k of zoom) if (s >= k.at) { z += (k.to - z) * Math.min(1, pop(k.at, 14)); zx = (k.x ?? 0.5) * W; zy = (k.y ?? 0.7) * H; }
  const sh = on("shake").reduce((a, k) => Math.max(a, 11 * (1 - (s - k.at) / (k.dur ?? 0.3))), 0);
  const box = (i: number) => ({ x: cards[i].x * W, y: cards[i].y * H, w: (cards[i].w ?? 0.26) * W, h: (cards[i].sub ? 128 : 104) * u });
  const travel = (g: number) => (rig && g > 3 ? rig.frames[g][0] - rig.frames[g - 3][0] : 0);
  return <Paper c={c}><AbsoluteFill style={{ transformOrigin: `${zx}px ${zy}px`, transform: `translate(${(rnd(f) - 0.5) * 2 * sh}px, ${(rnd(f + 50) - 0.5) * 2 * sh}px) scale(${z})` }}>
    {(title || bigLogo) && <div style={{ position: "absolute", top: H * (H > W ? 0.115 : 0.05), left: 70 * u, right: 70 * u, textAlign: "center", fontFamily: c.font, transform: `scale(${pop(0, 13)})` }}>
      {bigLogo && logo && <Img src={staticFile(logo)} style={{ width: 235 * u, display: "block", margin: "0 auto 8px" }} />}
      {kicker && <div style={{ display: "inline-block", background: role(c, color), color: "#fff", fontWeight: 800, fontSize: 36 * u, padding: `${8 * u}px ${28 * u}px`, borderRadius: 40 * u }}>{kicker}</div>}
      {title && <div style={{ marginTop: 14 * u, fontWeight: 900, fontSize: 84 * u, lineHeight: 1.12, color: role(c, color), textWrap: "balance" as any }}>{title}</div>}</div>}
    <svg width={W} height={H} style={{ position: "absolute" }} fontFamily={c.font}>
      {on("rays").map((k, i) => <g key={i} opacity={0.5 * interpolate(s - k.at, [0, 0.15, (k.dur ?? 1.6) - 0.2, k.dur ?? 1.6], [0, 1, 1, 0], clamp)}>{Array.from({ length: 16 }, (_, j) => <path key={j} transform={`translate(${ux} ${uy - 330 * u}) rotate(${j * 22.5 + f * 1.4})`} d={`M0 0L${-36 * u} ${-470 * u}L${36 * u} ${-470 * u}Z`} fill={c.highlight} />)}</g>)}
      {arrows.map((a, i) => { const A = box(a.from), Z = box(a.to), L = Z.x > A.x, x0 = A.x + (L ? 1 : -1) * (A.w / 2 + 12 * u), x1 = Z.x - (L ? 1 : -1) * (Z.w / 2 + 10 * u); const p = interpolate(s, [a.at, a.at + 0.6], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) }); if (p <= 0) return null;
        let wd = a.width ?? 13; for (const g of a.grow ?? []) if (s >= g.at) wd += (g.width - wd) * Math.min(1.12, pop(g.at, 9)); wd *= u; const hd = 18 * u + wd * 1.35, an = Math.atan2(Z.y - A.y, x1 - x0), ex = x0 + (x1 - x0) * p, ey = A.y + (Z.y - A.y) * p;
        return <g key={i} fill={role(c, a.color ?? "blue")} stroke={role(c, a.color ?? "blue")}>{Math.hypot(ex - x0, ey - A.y) > hd && <path d={`M${x0} ${A.y}L${ex - Math.cos(an) * hd} ${ey - Math.sin(an) * hd}`} strokeWidth={wd} strokeLinecap="round" fill="none" />}<path transform={`translate(${ex} ${ey}) rotate(${(an * 180) / Math.PI})`} d={`M0 0L${-hd * 1.15} ${-hd * 0.72}V${hd * 0.72}Z`} strokeWidth={5 * u} strokeLinejoin="round" /></g>; })}
      {cards.map((k, i) => { const b = box(i), col = role(c, k.color); return <g key={i} transform={`translate(${b.x} ${b.y}) scale(${pop(k.at)})`} textAnchor="middle"><rect x={-b.w / 2} y={-b.h / 2} width={b.w} height={b.h} rx={26 * u} fill="#fff" /><rect x={-b.w / 2} y={-b.h / 2} width={b.w} height={b.h} rx={26 * u} fill={col} fillOpacity={0.12} stroke={col} strokeWidth={6 * u} />
        {k.sub && <text y={-15 * u} fontSize={30 * u} fontWeight={800} fill={col}>{k.sub}</text>}<text y={(k.sub ? 34 : 15) * u} fontSize={Math.min(42 * u, (b.w * 1.45) / Math.max(4, k.text.length))} fontWeight={900} fill={INK}>{k.text}</text></g>; })}
      <ellipse cx={ux} cy={uy - hop * us * 0.62} rx={330 * us * 0.62 * Math.max(0.55, 1 + hop / 160)} ry={14 * u} fill="#B3CFFF" opacity={0.6} />
      {Array.from({ length: 12 }, (_, i) => { const g = F - i, v = travel(g); if (!rig || Math.abs(v) < 12) return null; const [x, y] = rig.frames[g], d = Math.sign(v); return <g key={i}><circle cx={x - d * (60 + i * 5) * u} cy={y - (8 + i * 5 + rnd(g) * 22) * u} r={(9 + rnd(g + 3) * 13) * (1 + i * 0.07) * u} fill="#B3CFFF" opacity={0.75 * (1 - i / 12)} />
        {i < 3 && [0, 1, 2].map((k) => <path key={k} d={`M${x - d * (150 + rnd(g + k) * 40) * u} ${y - (150 + k * 140 + rnd(g * 3 + k) * 60) * u}h${-d * (70 + rnd(g + k * 5) * 90) * u}`} stroke={c.accent3} strokeWidth={6 * u} strokeLinecap="round" opacity={0.35 * (1 - i / 3)} />)}</g>; })}
      {on("wind").length > 0 && [0, 1, 2, 3, 4, 5].map((i) => <path key={i} d={`M${((f * 60 + i * 330) % (W * 1.4)) - W * 0.2} ${uy - (620 - i * 95) * u}h${(120 + rnd(i) * 160) * u}`} stroke={c.accent2} strokeWidth={9 * u} strokeLinecap="round" opacity={0.5} />)}
      {fx.filter((k) => k.type === "hearts" && s >= k.at).map((k, n) => Array.from({ length: 26 }, (_, i) => { const q = f - k.at * fps - rnd(i + 2) * 26; if (q < 0) return null; const x = ux + ((rnd(i + 8) - 0.5) * 620 + (rnd(i) - 0.5) * 14 * q + Math.sin(q / 5 + i) * 14) * u, y = uy - (290 + (6 + rnd(i + 5) * 9) * q) * u;
        return <path key={n + "-" + i} transform={`translate(${x} ${y}) scale(${(0.7 + rnd(i + 4)) * Math.min(1, q / 6) * u})`} d="M0 24C-40 0 -24 -30 0 -10C24 -30 40 0 0 24Z" fill={i % 3 ? c.accent : c.accent2} opacity={interpolate(q, [28, 40], [1, 0], clamp)} />; }))}
    </svg>
    {rig && <Img src={staticFile(`${rig.dir}/${String(F).padStart(5, "0")}.png`)} style={{ position: "absolute", left: ux - rig.ox * us, top: uy - rig.oy * us, width: rig.w * us, height: rig.h * us, maxWidth: "none", transformOrigin: `${rig.ox * us}px ${rig.oy * us}px`, transform: `scale(${sx}, ${sy})` }} />}
    <svg width={W} height={H} style={{ position: "absolute" }} fontFamily={c.font}>
      {on("burst").map((k, n) => { const e = 1 - Math.pow(1 - (s - k.at) / (k.dur ?? 0.5), 3), r = 360 * u; return <g key={n}>{Array.from({ length: 14 }, (_, i) => { const a = (i / 14) * Math.PI * 2 + 0.2, r0 = r * (0.45 + 0.5 * e), r1 = r * (0.6 + 0.52 * e), [x, y] = [face[0], face[1] + 130 * u]; return <path key={i} d={`M${x + Math.cos(a) * r0} ${y + Math.sin(a) * r0}L${x + Math.cos(a) * r1} ${y + Math.sin(a) * r1}`} stroke={role(c, (["orange", "pink", "blue"] as Role[])[i % 3])} strokeWidth={13 * u * (1.02 - e)} strokeLinecap="round" />; })}</g>; })}
      {fx.filter((k) => k.type === "confetti" && s >= k.at).map((k, n) => Array.from({ length: 34 }, (_, i) => { const q = f - k.at * fps; return <rect key={n + "-" + i} x={-9 * u} y={-14 * u} width={18 * u} height={28 * u} rx={4 * u} transform={`translate(${ux + (rnd(i) - 0.5) * 34 * q * u} ${uy - 300 * u + ((-24 - rnd(i + 5) * 22) * q + 0.95 * q * q) * u}) rotate(${q * (8 + i)}) scale(1 ${Math.cos(q / 3 + i)})`} fill={c.series[i % 4]} opacity={interpolate(q, [28, 40], [1, 0], clamp)} />; }))}
      {pops.map((k, i) => { const end = k.at + (k.dur ?? 1); if (s < k.at || s > end) return null; const sz = (k.size ?? 78) * u; return <text key={i} transform={`translate(${k.x * W} ${k.y * H}) rotate(${k.tilt ?? -7}) scale(${pop(k.at, 8) * interpolate(s, [end - 0.13, end], [1, 0], clamp)})`} textAnchor="middle" fontWeight={900} fontSize={sz} fill={role(c, k.color ?? "pink")} stroke="#fff" strokeWidth={sz * 0.2} paintOrder="stroke" strokeLinejoin="round">{k.text}</text>; })}
    </svg>
  </AbsoluteFill></Paper>;
};
