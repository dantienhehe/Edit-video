import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { KineticTitle, LowerThird, StatReveal } from "./compositions";
import { BaseProps } from "./theme";

// Duration and size come from props, so the pipeline can fit each scene to its narration.
const meta: CalculateMetadataFunction<BaseProps> = ({ props }) => ({
  durationInFrames: props.durationInFrames,
  width: props.width,
  height: props.height,
});

const base = { durationInFrames: 120, width: 1920, height: 1080 };

export const Root: React.FC = () => (
  <>
    <Composition id="KineticTitle" component={KineticTitle as any} fps={30} {...base} calculateMetadata={meta as any}
      defaultProps={{ ...base, words: ["Giá", "trị", "thời", "gian", "của", "tiền"], highlight: [4, 5] }} />
    <Composition id="StatReveal" component={StatReveal as any} fps={30} {...base} calculateMetadata={meta as any}
      defaultProps={{ ...base, value: 87, suffix: "%", label: "học viên đạt điểm mục tiêu" }} />
    <Composition id="LowerThird" component={LowerThird as any} fps={30} {...base} calculateMetadata={meta as any}
      defaultProps={{ ...base, name: "Nguyễn Văn A", role: "Giảng viên ACCA" }} />
  </>
);
