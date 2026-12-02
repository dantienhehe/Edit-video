import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { KineticTitle, LowerThird, StatReveal } from "./compositions";
import { Bars, Donut, EndCard, IconCards, ImageCallout, Lines, MascotSay, QuoteCard, SectionCard, StatChips, TermEquation } from "./explainer";
import { BaseProps } from "./theme";

// Duration and size come from props, so the pipeline can fit each scene to its narration.
const meta: CalculateMetadataFunction<BaseProps> = ({ props }) => ({
  durationInFrames: props.durationInFrames, width: props.width, height: props.height,
});
const base = { durationInFrames: 150, width: 1920, height: 1080 };
const UNI = {
  bg: "#FFEFDA", bg_alt: "#FFE6EA", paper: "#FFFFFF", fg: "#B7192F", muted: "#316DD3", accent: "#F60354", accent2: "#FF9101",
  accent3: "#316DD3", highlight: "#FFD398", series: ["#B7192F", "#F60354", "#FF9101", "#316DD3", "#FFB5C0", "#B3CFFF"], font: "Montserrat",
};
const M = "brands/unigroup/mascot/";
const reg = (id: string, component: any, props: object) => (
  <Composition key={id} id={id} component={component} fps={30} {...base} calculateMetadata={meta as any} defaultProps={{ ...base, theme: UNI, ...props }} />
);

export const Root: React.FC = () => (
  <>
    {reg("KineticTitle", KineticTitle, { words: ["Giá", "trị", "thời", "gian", "của", "tiền"], highlight: [2, 3] })}
    {reg("StatReveal", StatReveal, { value: 87, suffix: "%", label: "học viên đạt điểm mục tiêu" })}
    {reg("LowerThird", LowerThird, { name: "Nguyễn Văn A", role: "Giảng viên ACCA" })}
    {reg("SectionCard", SectionCard, { text: "Vì sao tiền hôm nay đáng giá hơn?", kicker: "Phần 1", mascot: M + "thinking_question.png" })}
    {reg("MascotSay", MascotSay, { text: "Lãi kép là kỳ quan thứ tám của thế giới!", emphasis: "kỳ quan thứ tám", mascot: M + "point.png" })}
    {reg("Bars", Bars, { title: "Doanh thu theo năm", labels: ["2022", "2023", "2024", "2025"], values: [12, 18, 25, 40], unit: " tỷ" })}
    {reg("Donut", Donut, { title: "Cơ cấu GDP", labels: ["Tiêu dùng", "Đầu tư", "Chính phủ", "Xuất khẩu"], values: [60, 20, 12, 8], calloutText: "Tiêu dùng" })}
    {reg("Lines", Lines, { title: "Thu nhập và chi tiêu", x: ["T9", "T10", "T11", "T12", "T1", "T2"], series: [{ name: "Thu nhập", values: [20, 20, 20, 20, 21, 21] }, { name: "Chi tiêu", values: [19, 20, 20, 20, 20, 20] }], events: [{ at: 1, label: "Nghe tin" }, { at: 4, label: "Nhận lương" }] })}
    {reg("TermEquation", TermEquation, { title: "Công thức", terms: ["Giá trị tương lai", { op: "=" }, "Giá trị hiện tại", { op: "×" }, "(1 + lãi suất)ⁿ"] })}
    {reg("QuoteCard", QuoteCard, { quote: "Lãi kép là sức mạnh lớn nhất trong vũ trụ.", name: "Albert Einstein", role: "(tương truyền)", emphasis: "sức mạnh lớn nhất" })}
    {reg("IconCards", IconCards, { title: "Ba lý do", items: [{ icon: "TrendingUp", label: "Sinh lời" }, { icon: "Flame", label: "Lạm phát" }, { icon: "ShieldAlert", label: "Rủi ro" }] })}
    {reg("StatChips", StatChips, { title: "UniWrite", stats: [{ value: 90, prefix: ">", suffix: "%", label: "KLTN trên 8" }, { value: 500, prefix: ">", label: "mentees" }] })}
    {reg("ImageCallout", ImageCallout, { src: "brands/unigroup/logos/unigroup.png", label: "Logo", source: "UniGroup" })}
    {reg("EndCard", EndCard, { headline: "Học cùng UniTutor", cta: "Inbox để nhận tư vấn", logo: "brands/unigroup/logos/unitutor.png", mascot: M + "thumbs_up_both.png" })}
  </>
);
