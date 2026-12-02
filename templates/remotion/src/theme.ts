import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const FONT = "Be Vietnam Pro";

const files: [string, string, string][] = [
  ["Be Vietnam Pro", "400", "BeVietnamPro-Regular.ttf"],
  ["Be Vietnam Pro", "500", "BeVietnamPro-Medium.ttf"],
  ["Be Vietnam Pro", "600", "BeVietnamPro-SemiBold.ttf"],
  ["Be Vietnam Pro", "700", "BeVietnamPro-Bold.ttf"],
  ["Be Vietnam Pro", "800", "BeVietnamPro-ExtraBold.ttf"],
  ["Montserrat", "300", "Montserrat-Light.ttf"],
  ["Montserrat", "400", "Montserrat-Regular.ttf"],
  ["Montserrat", "500", "Montserrat-Medium.ttf"],
  ["Montserrat", "600", "Montserrat-SemiBold.ttf"],
  ["Montserrat", "700", "Montserrat-Bold.ttf"],
  ["Montserrat", "800", "Montserrat-ExtraBold.ttf"],
  ["Montserrat", "900", "Montserrat-Black.ttf"],
];
for (const [family, weight, file] of files) {
  loadFont({ family, url: staticFile(`fonts/${file}`), weight }).catch(() => undefined);
}

/** Neutral defaults; the pipeline always passes the brand theme in props.theme. */
export const THEME = {
  bg: "#0F172A",
  bg_alt: "#1E293B",
  paper: "#FFFFFF",
  fg: "#F8FAFC",
  muted: "#94A3B8",
  accent: "#38BDF8",
  accent2: "#F59E0B",
  accent3: "#22C55E",
  highlight: "#FDE68A",
  series: ["#38BDF8", "#F59E0B", "#22C55E", "#EF4444", "#A78BFA", "#F472B6"],
  font: FONT,
  bgStyle: "paper",
  grid_line: "#E2E8F0",
  decor: false,
  transition: "none",
};
export type Theme = Omit<typeof THEME, "bgStyle" | "transition"> & { bgStyle: string; transition: string };

export type BaseProps = {
  durationInFrames: number;
  width: number;
  height: number;
  theme?: Partial<Theme>;
  brand?: string; // folder under public/brands
  logo?: string; // path relative to public/
  voiceEnv?: number[]; // narration loudness per frame (pipeline)
  presenter?: string; // mascot image that "talks"
};

export const useThemeOf = (t?: Partial<Theme>): Theme => ({ ...THEME, ...(t || {}) } as Theme);
