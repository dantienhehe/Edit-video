/** Stickman studio: a jointed stick figure rig with a pose library, hand-drawn line boil, talking mouth (voiceEnv),
 *  props, speech/thought bubbles and a whiteboard. Colours come only from the brand theme.
 *
 *  StickScene props:
 *    title?: string                         sticker headline (top)
 *    board?: { title?: string, lines: string[] }   whiteboard on the left; lines reveal one by one
 *    characters?: [{ id: "a", x: 0.62, color?: "fg" | "accent" | "accent2" | "accent3", facing?: 1 | -1 }]
 *    beats: [{ who?: "a", pose: PoseName, say?: string, think?: string, prop?: PropName, at?: seconds, moveTo?: 0..1 }]
 *  Beats without `at` are spread evenly over the scene. Poses: see POSES. Props: see Prop().
 */
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BaseProps, Theme, useThemeOf } from "./theme";
import { clamp, Paper, Sticker } from "./kit";

type Pose = { torso: number; head: number; ls: number; le: number; rs: number; re: number; lh: number; lk: number; rh: number; rk: number; y: number; face: "neutral" | "happy" | "sad" | "surprised" };
// angles in degrees, 0 = pointing straight down, positive = rotating toward the way the character faces; y = hip offset (units, − = up)
export const POSES: Record<string, Pose> = {
  stand:    { torso: 0, head: 0, ls: -12, le: 8, rs: 12, re: -8, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "neutral" },
  happy:    { torso: 0, head: -4, ls: -18, le: 10, rs: 18, re: -10, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "happy" },
  wave:     { torso: 0, head: -4, ls: -12, le: 8, rs: 150, re: 25, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "happy" },
  point:    { torso: 4, head: 2, ls: -14, le: 10, rs: 92, re: 0, lh: -6, lk: 0, rh: 8, rk: 0, y: 0, face: "neutral" },
  present:  { torso: -4, head: -6, ls: -14, le: 10, rs: 125, re: 8, lh: -6, lk: 0, rh: 8, rk: 0, y: 0, face: "happy" },
  think:    { torso: 2, head: 10, ls: -25, le: 70, rs: 28, re: 140, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "neutral" },
  idea:     { torso: -2, head: -10, ls: -14, le: 10, rs: 170, re: 0, lh: -6, lk: 0, rh: 6, rk: 0, y: -4, face: "surprised" },
  cheer:    { torso: 0, head: -10, ls: -155, le: -15, rs: 155, re: 15, lh: -12, lk: -10, rh: 12, rk: -10, y: -14, face: "happy" },
  jump:     { torso: 0, head: -8, ls: -140, le: -20, rs: 140, re: 20, lh: 25, lk: -70, rh: -10, rk: -60, y: -34, face: "happy" },
  shrug:    { torso: 0, head: 8, ls: -60, le: -95, rs: 60, re: 95, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "neutral" },
  sad:      { torso: 14, head: 28, ls: -4, le: 2, rs: 4, re: -2, lh: -4, lk: 0, rh: 4, rk: 0, y: 2, face: "sad" },
  facepalm: { torso: 8, head: 18, ls: -10, le: 6, rs: 38, re: 150, lh: -6, lk: 0, rh: 6, rk: 0, y: 0, face: "sad" },
  surprised:{ torso: -6, head: -10, ls: -45, le: -40, rs: 45, re: 40, lh: -10, lk: 0, rh: 10, rk: 0, y: -2, face: "surprised" },
  sit:      { torso: 0, head: 0, ls: -10, le: 30, rs: 10, re: -30, lh: 88, lk: -88, rh: 84, rk: -84, y: 30, face: "neutral" },
  type:     { torso: 8, head: 12, ls: 58, le: 34, rs: 66, re: 30, lh: 88, lk: -88, rh: 84, rk: -84, y: 30, face: "neutral" },
  walk:     { torso: 4, head: 0, ls: -25, le: 10, rs: 25, re: -10, lh: -22, lk: 0, rh: 22, rk: 0, y: 0, face: "neutral" },
};
export type PoseName = keyof typeof POSES;

const L = { head: 15, neck: 4, torso: 40, ua: 25, fa: 23, th: 33, sh: 33 };
const rad = (d: number) => (d * Math.PI) / 180;
const pt = (x: number, y: number, len: number, ang: number, facing: number): [number, number] => [x + facing * len * Math.sin(rad(ang)), y + len * Math.cos(rad(ang))];
const noise = (n: number) => { const x = Math.sin(n * 12.9898) * 43758.5453; return x - Math.floor(x) - 0.5; };
const mix = (a: Pose, b: Pose, t: number): Pose => {
  const o: any = { face: t < 0.5 ? a.face : b.face };
  (Object.keys(a) as (keyof Pose)[]).forEach((k) => { if (k !== "face") o[k] = (a[k] as number) + ((b[k] as number) - (a[k] as number)) * t; });
  return o;
};

/** One figure. (x, groundY) = feet on the ground, u = px per rig unit. */
const Figure: React.FC<{ pose: Pose; x: number; groundY: number; u: number; color: string; paper: string; facing: number; talk: number; f: number; seed: number }> =
  ({ pose, x, groundY, u, color, paper, facing, talk, f, seed }) => {
    const j = (k: number) => noise(Math.floor(f / 3) * 7 + seed * 31 + k) * 2.2; // line boil on twos-ish
    const hipY = groundY - (L.th + L.sh) * u + pose.y * u;
    const hip: [number, number] = [x, hipY];
    const neck = pt(hip[0], hip[1], -L.torso * u, pose.torso + j(1), facing);
    const headC = pt(neck[0], neck[1], -(L.neck + L.head) * u, pose.torso + pose.head + j(2), facing);
    const limb = (base: [number, number], a1: number, l1: number, a2: number, l2: number, k: number) => {
      const m = pt(base[0], base[1], l1 * u, a1 + j(k), facing);
      const e = pt(m[0], m[1], l2 * u, a1 + a2 + j(k + 1), facing);
      return `M${base[0]} ${base[1]}L${m[0]} ${m[1]}L${e[0]} ${e[1]}`;
    };
    const shoulder = pt(neck[0], neck[1], 3 * u, pose.torso + 180, facing);
    const sw = Math.max(3, u * 3.2);
    const eyeY = headC[1] - 2 * u, eyeX = headC[0] + facing * 4 * u;
    const mouthOpen = Math.min(1, talk * 1.6);
    const mouth = pose.face === "happy" || pose.face === "neutral" && mouthOpen < 0.15
      ? `M${eyeX - facing * 4 * u} ${headC[1] + 5 * u}Q${eyeX} ${headC[1] + (pose.face === "happy" ? 10 : 7) * u} ${eyeX + facing * 3 * u} ${headC[1] + 5 * u}`
      : pose.face === "sad" ? `M${eyeX - facing * 4 * u} ${headC[1] + 8 * u}Q${eyeX} ${headC[1] + 4 * u} ${eyeX + facing * 3 * u} ${headC[1] + 8 * u}` : "";
    return <g fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round">
      <path d={limb(shoulder, pose.ls, L.ua, pose.le, L.fa, 10)} opacity={0.55} />
      <path d={limb(hip, pose.lh, L.th, pose.lk, L.sh, 20)} opacity={0.55} />
      <path d={`M${hip[0]} ${hip[1]}L${neck[0]} ${neck[1]}`} />
      <path d={limb(hip, pose.rh, L.th, pose.rk, L.sh, 30)} />
      <path d={limb(shoulder, pose.rs, L.ua, pose.re, L.fa, 40)} />
      <circle cx={headC[0]} cy={headC[1]} r={L.head * u} fill={paper} />
      <circle cx={eyeX} cy={eyeY} r={sw * 0.45} fill={color} stroke="none" />
      <circle cx={eyeX - facing * 6 * u} cy={eyeY} r={sw * 0.45} fill={color} stroke="none" />
      {pose.face === "surprised" || mouthOpen >= 0.15
        ? <ellipse cx={eyeX - facing * 1 * u} cy={headC[1] + 6 * u} rx={2.4 * u} ry={(1 + 3 * mouthOpen) * u} fill={color} stroke="none" />
        : <path d={mouth} strokeWidth={sw * 0.7} />}
    </g>;
  };

const Prop: React.FC<{ name: string; x: number; y: number; u: number; c: Theme; p: number }> = ({ name, x, y, u, c, p }) => {
  const s = u * 1.2, sw = Math.max(2.5, u * 2.6);
  const g = (child: React.ReactNode) => <g transform={`translate(${x} ${y}) scale(${p})`} strokeLinecap="round" strokeLinejoin="round">{child}</g>;
  switch (name) {
    case "idea": return g(<><circle r={11 * s} fill={c.highlight} stroke={c.accent2} strokeWidth={sw} /><path d={`M${-4 * s} ${12 * s}h${8 * s}M${-3 * s} ${16 * s}h${6 * s}`} stroke={c.accent2} strokeWidth={sw} />
      {[0, 60, 120, 180, 240, 300].map((a) => <path key={a} d={`M${Math.cos(rad(a)) * 15 * s} ${Math.sin(rad(a)) * 15 * s}L${Math.cos(rad(a)) * 20 * s} ${Math.sin(rad(a)) * 20 * s}`} stroke={c.accent2} strokeWidth={sw * 0.8} />)}</>);
    case "question": return g(<text fontSize={34 * s} fontWeight={900} fill={c.accent} textAnchor="middle" fontFamily={c.font}>?</text>);
    case "exclaim": return g(<text fontSize={34 * s} fontWeight={900} fill={c.accent} textAnchor="middle" fontFamily={c.font}>!</text>);
    case "heart": return g(<path d={`M0 ${8 * s}C${-14 * s} ${-2 * s} ${-8 * s} ${-14 * s} 0 ${-6 * s}C${8 * s} ${-14 * s} ${14 * s} ${-2 * s} 0 ${8 * s}Z`} fill={c.accent} />);
    case "coin": return g(<><circle r={10 * s} fill={c.highlight} stroke={c.accent2} strokeWidth={sw} /><text y={5 * s} fontSize={14 * s} fontWeight={900} fill={c.accent2} textAnchor="middle" fontFamily={c.font}>$</text></>);
    case "trophy": return g(<path d={`M${-9 * s} ${-12 * s}h${18 * s}v${8 * s}a${9 * s} ${9 * s} 0 0 1 ${-18 * s} 0zM0 ${5 * s}v${6 * s}M${-6 * s} ${12 * s}h${12 * s}`} fill={c.highlight} stroke={c.accent2} strokeWidth={sw} />);
    case "clock": return g(<><circle r={11 * s} fill={c.paper} stroke={c.fg} strokeWidth={sw} /><path d={`M0 0V${-7 * s}M0 0L${5 * s} ${3 * s}`} stroke={c.fg} strokeWidth={sw} /></>);
    case "book": return g(<path d={`M0 ${-8 * s}C${-6 * s} ${-12 * s} ${-14 * s} ${-11 * s} ${-16 * s} ${-9 * s}V${9 * s}C${-12 * s} ${7 * s} ${-5 * s} ${7 * s} 0 ${11 * s}C${5 * s} ${7 * s} ${12 * s} ${7 * s} ${16 * s} ${9 * s}V${-9 * s}C${14 * s} ${-11 * s} ${6 * s} ${-12 * s} 0 ${-8 * s}ZM0 ${-8 * s}V${11 * s}`} fill={c.paper} stroke={c.accent3} strokeWidth={sw} />);
    case "paper": return g(<><rect x={-11 * s} y={-14 * s} width={22 * s} height={28 * s} rx={2 * s} fill={c.paper} stroke={c.fg} strokeWidth={sw} />{[-6, -1, 4].map((yy) => <path key={yy} d={`M${-6 * s} ${yy * s}h${12 * s}`} stroke={c.muted} strokeWidth={sw * 0.7} />)}</>);
    case "check": return g(<><circle r={12 * s} fill={c.accent3} /><path d={`M${-5 * s} 0l${4 * s} ${4 * s}l${7 * s} ${-8 * s}`} stroke="#FFFFFF" strokeWidth={sw * 1.2} fill="none" /></>);
    case "cross": return g(<><circle r={12 * s} fill={c.accent} /><path d={`M${-5 * s} ${-5 * s}l${10 * s} ${10 * s}M${5 * s} ${-5 * s}l${-10 * s} ${10 * s}`} stroke="#FFFFFF" strokeWidth={sw * 1.2} /></>);
    default: return null;
  }
};

type Beat = { who?: string; pose: string; say?: string; think?: string; prop?: string; at?: number; moveTo?: number };
export type StickSceneProps = BaseProps & {
  title?: string; board?: { title?: string; lines: string[] };
  characters?: { id: string; x: number; color?: string; facing?: number }[];
  beats: Beat[];
};

export const StickScene: React.FC<StickSceneProps> = ({ title, board, characters, beats, theme, voiceEnv }) => {
  const c = useThemeOf(theme);
  const f = useCurrentFrame();
  const { width, height, fps, durationInFrames: D } = useVideoConfig();
  const tall = height > width;
  const chars = characters && characters.length ? characters : [{ id: "a", x: board ? 0.68 : 0.5 }];
  const groundY = height * (tall ? 0.8 : 0.83);
  const u = (height * (tall ? 0.32 : 0.5)) / 140;
  const start = 4, span = D * 0.85 - start;
  const timed = beats.map((b, i) => ({ ...b, who: b.who || chars[0].id, f0: b.at !== undefined ? Math.round(b.at * fps) : Math.round(start + (i * span) / Math.max(beats.length, 1)) }));
  const env = voiceEnv && voiceEnv.length ? (voiceEnv[Math.min(f, voiceEnv.length - 1)] || 0) : 0;
  const colorOf = (k?: string) => (k && (c as any)[k]) || c.fg;
  return (
    <Paper c={c}>
      <AbsoluteFill>
        {title && <div style={{ position: "absolute", top: height * (tall ? 0.06 : 0.05), left: width * (tall ? 0.06 : 0), right: width * (tall ? 0.16 : 0), textAlign: "center", zIndex: 5 }}>
          <Sticker text={title} c={c} size={Math.min(width, height) * (tall ? 0.06 : 0.048)} variant="marker" /></div>}
        {/* ground line */}
        <svg width={width} height={height} style={{ position: "absolute" }}>
          <path d={`M${width * 0.04} ${groundY + 2}Q${width * 0.5} ${groundY - 4 + noise(Math.floor(f / 3)) * 2} ${width * 0.96} ${groundY + 2}`} stroke={c.fg} strokeWidth={Math.max(2, u * 1.6)} fill="none" strokeLinecap="round" opacity={0.35} />
        </svg>
        {board && (() => {
          const bx = width * (tall ? 0.07 : 0.06), bw = width * (tall ? 0.86 : 0.46), by = height * (tall ? 0.15 : 0.18), bh = height * (tall ? 0.29 : 0.58);
          const shown = (i: number) => interpolate(f, [8 + i * (D * 0.6) / Math.max(board.lines.length, 1), 16 + i * (D * 0.6) / Math.max(board.lines.length, 1)], [0, 1], clamp);
          return <div style={{ position: "absolute", left: bx, top: by, width: bw, height: bh, background: c.paper, border: `${u * 3}px solid ${c.fg}`, borderRadius: u * 6,
            boxShadow: `${u * 4}px ${u * 4}px 0 ${c.bg_alt}`, padding: u * 14, boxSizing: "border-box", fontFamily: c.font, color: c.fg }}>
            {board.title && <div style={{ fontWeight: 900, fontSize: u * 16, marginBottom: u * 8, color: c.accent }}>{board.title}</div>}
            {board.lines.map((ln, i) => <div key={i} style={{ fontWeight: 700, fontSize: u * (tall ? 13.2 : 13), lineHeight: 1.35, opacity: shown(i), transform: `translateX(${(1 - shown(i)) * -20}px)`, marginBottom: u * 4 }}>
              <span style={{ color: c.accent2 }}>• </span>{ln}</div>)}
          </div>;
        })()}
        {chars.map((ch, ci) => {
          const mine = timed.filter((b) => b.who === ch.id);
          let cur = mine.filter((b) => b.f0 <= f).pop();
          const prev = cur ? mine[mine.indexOf(cur) - 1] : undefined;
          const poseCur = POSES[cur?.pose || "stand"] || POSES.stand;
          const posePrev = POSES[prev?.pose || "stand"] || POSES.stand;
          const t = cur ? spring({ frame: f - cur.f0, fps, config: { damping: 16, mass: 0.7 } }) : 1;
          let pose = mix(posePrev, poseCur, Math.min(1, t));
          if ((cur?.pose || "stand") === "walk") { const ph = Math.sin(f / 4); pose = { ...pose, lh: -22 * ph, rh: 22 * ph, ls: 25 * ph, rs: -25 * ph, lk: Math.max(0, -20 * ph) * -1, rk: Math.max(0, 20 * ph) * -1 }; }
          if ((cur?.pose) === "wave") pose = { ...pose, re: 25 + Math.sin(f / 3) * 22 };
          // breathing + who is talking: the last beat with a `say` drives the mouth
          pose = { ...pose, y: pose.y + Math.sin(f / 12 + ci) * 0.6 };
          const talking = cur && (cur.say || chars.length === 1);
          // horizontal moves: interpolate x toward the latest beat's moveTo
          const moves = mine.filter((b) => b.moveTo !== undefined && b.f0 <= f);
          const lastMove = moves.pop(); const beforeMove = moves.pop();
          const x0 = (beforeMove?.moveTo ?? ch.x) * width, x1 = (lastMove?.moveTo ?? ch.x) * width;
          const x = lastMove ? x0 + (x1 - x0) * interpolate(f, [lastMove.f0, lastMove.f0 + fps * 1.2], [0, 1], clamp) : ch.x * width;
          const facing = ch.facing ?? (board && ch.x > 0.5 ? -1 : 1);
          const headTop = groundY - (L.th + L.sh + L.torso + L.neck + 2 * L.head) * u + pose.y * u;
          const propP = cur?.prop ? spring({ frame: f - cur.f0 - 4, fps, config: { damping: 9 } }) : 0;
          const bubble = cur?.say || cur?.think;
          const bp = bubble ? spring({ frame: f - cur!.f0 - 2, fps, config: { damping: 13 } }) : 0;
          const bw = tall && board ? width * 0.4 : Math.min(width * (tall ? 0.7 : 0.3), u * 170);
          const side = tall && board;  // portrait with a whiteboard: bubble beside the head, not over the board
          return <React.Fragment key={ch.id}>
            <svg width={width} height={height} style={{ position: "absolute" }}>
              <ellipse cx={x} cy={groundY + 3} rx={u * 26} ry={u * 4} fill={c.bg_alt} />
              <Figure pose={pose} x={x} groundY={groundY} u={u} color={colorOf(ch.color)} paper={c.paper} facing={facing} talk={talking ? env : 0} f={f} seed={ci} />
              {(cur?.pose === "type") && <g><rect x={x + facing * u * 30 - u * 30} y={groundY - u * 34} width={u * 60} height={u * 6} rx={u * 2} fill={c.fg} />
                <path d={`M${x + facing * u * 36} ${groundY - u * 34}L${x + facing * u * 46} ${groundY - u * 62}`} stroke={c.accent3} strokeWidth={u * 4} strokeLinecap="round" />
                <path d={`M${x + facing * u * 30} ${groundY - u * 28}V${groundY}`} stroke={c.fg} strokeWidth={u * 3} /></g>}
              {(cur?.pose === "sit" || cur?.pose === "type") && <path d={`M${x - facing * u * 14} ${groundY - u * 28}h${facing * u * 32}M${x - facing * u * 12} ${groundY - u * 28}V${groundY}M${x + facing * u * 14} ${groundY - u * 28}V${groundY}`} stroke={c.muted} strokeWidth={u * 3} strokeLinecap="round" />}
              {cur?.prop && <Prop name={cur.prop} x={x + facing * u * 26} y={headTop - u * 18} u={u} c={c} p={propP} />}
            </svg>
            {bubble && <div style={{ position: "absolute", left: side ? (x < width * 0.5 ? x + u * 26 : x - u * 26 - bw) : Math.min(Math.max(x - bw / 2 + facing * u * 40, width * 0.03), width * 0.97 - bw),
              top: side ? headTop - u * 6 : headTop - u * 26 - u * 60,
              width: bw, transform: `scale(${bp})`, transformOrigin: "bottom center", opacity: bp, zIndex: 6 }}>
              <div style={{ background: c.paper, border: `${u * 2.4}px ${cur?.think ? "dashed" : "solid"} ${c.fg}`, borderRadius: cur?.think ? u * 30 : u * 10, padding: `${u * 7}px ${u * 10}px`,
                fontFamily: c.font, fontWeight: 800, fontSize: u * 11.5, color: c.fg, lineHeight: 1.3, textAlign: "center", boxShadow: `${u * 3}px ${u * 3}px 0 ${c.fg}` }}>{bubble}</div>
            </div>}
          </React.Fragment>;
        })}
      </AbsoluteFill>
    </Paper>
  );
};

/** Pose sheet — every pose of the library, for the studio gallery and for picking poses. */
export const StickPoses: React.FC<BaseProps> = ({ theme }) => {
  const c = useThemeOf(theme); const f = useCurrentFrame(); const { width, height } = useVideoConfig();
  const names = Object.keys(POSES); const cols = 8, rows = Math.ceil(names.length / cols);
  const cw = width / cols, rh = (height * 0.9) / rows, u = rh / 240;
  return <Paper c={c}><svg width={width} height={height} style={{ position: "absolute" }}>
    {names.map((n, i) => { const cx = cw * (i % cols) + cw / 2, gy = height * 0.06 + rh * (Math.floor(i / cols) + 1) - rh * 0.12;
      return <g key={n}><Figure pose={POSES[n]} x={cx} groundY={gy} u={u} color={c.fg} paper={c.paper} facing={1} talk={0} f={f} seed={i} />
        <text x={cx} y={gy + rh * 0.1} textAnchor="middle" fontFamily={c.font} fontWeight={800} fontSize={u * 13} fill={c.accent}>{n}</text></g>; })}
  </svg></Paper>;
};
