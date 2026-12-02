import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const FONT = "Be Vietnam Pro";

const weights: [string, string][] = [
  ["400", "BeVietnamPro-Regular.ttf"],
  ["500", "BeVietnamPro-Medium.ttf"],
  ["600", "BeVietnamPro-SemiBold.ttf"],
  ["700", "BeVietnamPro-Bold.ttf"],
  ["800", "BeVietnamPro-ExtraBold.ttf"],
];
for (const [weight, file] of weights) {
  loadFont({ family: FONT, url: staticFile(`fonts/${file}`), weight });
}

export const THEME = {
  bg: "#0F172A",
  fg: "#F8FAFC",
  muted: "#94A3B8",
  accent: "#38BDF8",
  accent2: "#F59E0B",
};

export type BaseProps = {
  durationInFrames: number;
  width: number;
  height: number;
  theme?: Partial<typeof THEME>;
};
