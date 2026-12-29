import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { KineticTitle, LowerThird, StatReveal } from "./compositions";
import { Bars, Donut, EndCard, IconCards, ImageCallout, Lines, MascotSay, QuoteCard, SectionCard, StatChips, TermEquation } from "./explainer";
import { BaseProps } from "./theme";
import { AbstractPart, CheckChain, FindingsMap, SixToThree } from "./academic";
import { StickPoses, StickScene } from "./stickman";
import { PuzzleGap } from "./gap";
import { UniScene } from "./uniscene";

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
// Each composition is registered twice:
//   <Id>       clean defaults (only size + theme) — what the pipeline renders, so sample props never leak into a scene
//   <Id>-demo  the sample props below — for Remotion Studio previews and the studio gallery
const reg = (id: string, component: any, props: object) => [
  <Composition key={id} id={id} component={component} fps={30} {...base} calculateMetadata={meta as any} defaultProps={{ ...base, theme: UNI }} />,
  <Composition key={id + "-demo"} id={id + "-demo"} component={component} fps={30} {...base} calculateMetadata={meta as any} defaultProps={{ ...base, theme: UNI, ...props }} />,
];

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
    {reg("SixToThree", SixToThree, { title: "6 phần → 3 câu hỏi", questions: ["Vì sao đáng nghiên cứu?", "Muốn biết gì, bằng cách nào?", "Tìm thấy gì, có ích cho ai?"],
      parts: [["Importance", "#FFD398", "#FF9101"], ["Gap", "#FF9101", "#B7192F"], ["Objective", "#FFBFD4", "#F60354"], ["Method", "#B3CFFF", "#316DD3"], ["Key findings", "#FFB5C0", "#B7192F"], ["Implications", "#FFEFDA", "#FF9101"]].map(([label, fill, border]) => ({ label, fill, border })) })}
    {reg("AbstractPart", AbstractPart, { number: 1, question: "Vì sao đáng nghiên cứu?", tip: "1 câu Importance + 1 câu Gap", presenter: M + "point.png",
      parts: [{ label: "Importance", sub: "Tầm quan trọng", fill: "#FFEFDA", border: "#FF9101", mark: "#FFD398", text: "Nhiều giáo viên ngoại ngữ rời nghề sớm, trong khi một số vẫn giữ được nhiệt huyết đến khi nghỉ hưu.", marks: ["đến khi nghỉ hưu"] },
        { label: "Gap", sub: "Khoảng trống", fill: "#FFE6EA", border: "#B7192F", mark: "#FFB5C0", text: "Tuy nhiên, những yếu tố gắn với niềm vui lâu dài trong nghề vẫn ít được nghiên cứu.", marks: ["ít được nghiên cứu"] }] })}
    {reg("FindingsMap", FindingsMap, { number: 3, question: "Tìm thấy gì, có ích cho ai?", leftTitle: "Key findings", rightTitle: "Implications", presenter: M + "thumbs_up_both.png",
      pairs: [{ icon: "Compass", finding: "Được tự chủ nội dung & cách dạy", implication: "Tôn trọng quyền tự chủ chuyên môn" }, { icon: "Award", finding: "Thấy mình có năng lực, yêu môn học", implication: "Hỗ trợ phát triển năng lực" }, { icon: "Users", finding: "Quan hệ tốt với học sinh", implication: "Vun đắp quan hệ với học sinh & đồng nghiệp" }] })}
    {reg("CheckChain", CheckChain, { title: "Kiểm tra 3 chỗ nối", presenter: M + "cheer_certificate.png", links: [{ a: "Mục tiêu", b: "Khoảng trống" }, { a: "Cách đo", b: "Mục tiêu" }, { a: "Hàm ý", b: "Kết quả" }] })}
    {reg("PuzzleGap", PuzzleGap, { phase: "spot", pieces: ["Bài 1", "Bài 2", "Bài 3", "Bài 4", "Bài 5", "Bài 6", "Bài 7", "Bài 8"], label: "Research gap", presenter: M + "point.png" })}
    {reg("StickScene", StickScene, { title: "Deadline khoá luận", board: { title: "Kế hoạch 3 bước", lines: ["Chốt câu hỏi nghiên cứu", "Viết abstract 250 từ", "Nhờ mentor đọc lại"] },
      characters: [{ id: "a", x: 0.7 }], beats: [{ pose: "sad", say: "Còn 2 tuần mà chưa viết gì..." }, { pose: "think", think: "Bắt đầu từ đâu nhỉ?" }, { pose: "idea", prop: "idea", say: "Chia nhỏ thành 3 bước!" }, { pose: "cheer", prop: "check" }] })}
    {reg("StickDuo", StickScene, { characters: [{ id: "a", x: 0.3, color: "fg" }, { id: "b", x: 0.7, color: "accent3", facing: -1 }],
      beats: [{ who: "a", pose: "wave", say: "Abstract của bạn dài quá!" }, { who: "b", pose: "shrug", say: "Mình không biết bỏ gì..." }, { who: "a", pose: "present", prop: "paper", say: "Giữ 3 câu hỏi thôi." }, { who: "b", pose: "cheer", prop: "idea" }] })}
    {/* mascot thật diễn hoạt: chạy qua vagent.build (khung nhân vật do vagent/uni dựng), xem docs/UNI.md */}
    {reg("UniScene", UniScene, { title: "Uni giải đáp", kicker: "UniWrite" })}
    {reg("StickPoses", StickPoses, {})}
  </>
);
