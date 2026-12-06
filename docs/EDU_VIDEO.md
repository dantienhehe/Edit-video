# Sư phạm cho video (học từ Education Agent Skills)

Studio làm video **dạy và bán khoá học** (UniTutor ACCA/CFA, UniWrite NCKH, 86HSK). Video đẹp mà người xem không nhớ được gì
là video hỏng. Tài liệu này quy đổi khoa học học tập thành luật dựng cụ thể cho công cụ của mình.

Nguồn: 12 skill trong `.claude/skills/edu-*` lấy từ [Education Agent Skills Library](https://github.com/GarethManning/education-agent-skills)
(Gareth Manning, **CC BY-SA 4.0**: ghi nguồn; bản phỏng theo giữ cùng giấy phép). Cơ sở: Mayer (2009, multimedia learning),
Sweller (cognitive load), Paivio (dual coding), Renkl & Atkinson (worked example fading), Roediger & Karpicke (retrieval practice),
Rosenshine, Adams & McLaren (erroneous examples).

## 1. Mười nguyên tắc Mayer → cách làm trong công cụ

| Nguyên tắc | Nghĩa | Trong công cụ |
|---|---|---|
| **Coherence** (bỏ thứ trang trí) | Hình, nhạc, sticker không mang thông tin làm người xem học kém hơn | Mỗi đồ hoạ phải trả lời "nó cho thấy điều gì lời nói không nói được?". Không ảnh stock minh hoạ cho vui; nhạc nền ≤ −24 dB |
| **Signaling** (dẫn mắt) | Màu, mũi tên, khoanh, đánh số chỉ chỗ quan trọng | Màu vai trò brand cố định cho 1 khái niệm cả video (`accent3`/`accent2`/`accent`); `highlight`, `VMGridToBars` làm mờ phần phụ |
| **Redundancy** | Lời đọc + nguyên văn chữ chạy trên hình cùng lúc làm quá tải | Video giải thích nhiều đồ hoạ: **không đốt phụ đề** (giao `.srt`), chữ trên hình chỉ là từ khoá. Ngoại lệ: video dọc mạng xã hội (xem không tiếng) giữ phụ đề nhưng đồ hoạ chừa đáy 12% |
| **Spatial contiguity** | Nhãn đặt sát vật thể, không dùng chú thích riêng | Nhãn nằm trên cột/ô (`Bars`, `VMBarsMorph`); không bảng chú giải |
| **Temporal contiguity** | Hình xuất hiện đúng lúc nói tới | `vagent.reel` neo đồ hoạ theo lời (`at: "<lời>"`); Remotion/Manim dựng theo thời lượng lời dẫn |
| **Segmenting** | Chia nhỏ, mỗi đoạn 1 ý | Cảnh 5–15 s, 1 ý/cảnh; video > 3 phút có chương (`VMChapter`, `vagent.longform`) |
| **Pre-training** | Dạy thuật ngữ trước khi dùng | Cảnh đầu định nghĩa thuật ngữ khó (`TermEquation`, `VMEquation`) trước khi giải bài |
| **Modality** | Giải thích bằng lời + hình, không bằng khối chữ | Không quá 12 từ chữ trên một khung; phần giải thích để giọng đọc |
| **Personalization** | Văn nói, ngôi thứ nhất/thứ hai | "Mình", "bạn"; scriptwriter đã quy định |
| **Voice** | Giọng người tự nhiên | Giọng Gemini/Edge đã duyệt; piper chỉ cho bản nháp |

**Thông tin chạy qua (transient information):** số liệu, công thức nói xong là biến mất → giữ trên hình ít nhất 0,5 s + 1 s/3 từ
(`vagent.qc audit` đã báo "đọc không kịp"), con số chốt giữ đến hết cảnh.

## 2. Năm dạng video có cơ sở học tập (recipe)

| Recipe | Dựa trên skill | Khi nào |
|---|---|---|
| `worked-example` | edu-worked-example-fading-designer, edu-think-aloud-script-generator, edu-cognitive-load-analyser | Giải 1 bài ACCA/CFA/thống kê từng bước, giọng "nghĩ thành lời"; cuối video **mờ dần**: bước cuối để người xem tự làm |
| `erroneous-example` | edu-erroneous-example-designer | "Lỗi sai này mất điểm": cho xem lời giải sai → người xem đoán lỗi (2–3 s) → chỉ lỗi → sửa → luật rút ra |
| `retrieval-quiz` | edu-retrieval-practice-generator, edu-hinge-question-designer | 3 câu hỏi nhanh, đếm ngược 3 s, rồi đáp án + giải thích 1 câu; câu sai phổ biến làm phương án nhiễu |
| `visual-math` (đã có) | edu-cpa-sequence-designer, edu-dual-coding-designer | Cụ thể (đồ vật, tình huống) → hình (bảng, cột, vòng) → trừu tượng (công thức) |
| Hook cho mọi video | edu-lesson-opening-designer, edu-elaborative-interrogation-generator | Câu hỏi "vì sao…?" có xung đột với hiểu biết thường ngày, không phải lời chào |

Từ vựng (86HSK, thuật ngữ ACCA): `edu-vocabulary-tiering-tool` chọn từ tầng 2–3 đáng dạy, mỗi video ≤ 5 từ mới.

## 3. Cách gọi trong quy trình
- **Kịch bản** (agent `scriptwriter`): video dạy kiến thức → chạy checklist §4 trước khi trả kịch bản; dạng bài giải → đọc
  `.claude/skills/edu-worked-example-fading-designer/SKILL.md` + `edu-think-aloud-script-generator`.
- **Storyboard** (agent `director`): chọn hình theo cấu trúc kiến thức (edu-dual-coding-designer §2): quy trình → `Process`/`VMLoopHeat`;
  so sánh → `Compare`/`VMCompare`; phần–toàn thể → `Donut`; thời gian → `Lines`/`VMBarsMorph`; công thức → `TermEquation`/`VMEquation`.
- **Soi lỗi** (agent `critic`): thêm mục sư phạm §4.
- **Kiểm chứng** (agent `fact-checker`): giao thức edu-ai-hallucination-fact-check-protocol — mọi số liệu, tên, trích dẫn phải có nguồn mở được.

## 4. Checklist sư phạm (dán vào kịch bản / phiếu QC)
- [ ] Video dạy đúng **1 ý chính**; nói được ý đó trong 1 câu.
- [ ] Hook là câu hỏi/nghịch lý, không phải "Xin chào các bạn".
- [ ] Thuật ngữ mới được định nghĩa trước khi dùng; ≤ 5 thuật ngữ mới.
- [ ] Mỗi đồ hoạ mang thông tin (bỏ sticker/ảnh trang trí); màu = ý nghĩa, giữ nhất quán.
- [ ] Không chiếu nguyên văn lời đọc thành khối chữ; chữ trên hình ≤ 12 từ/khung.
- [ ] Có ít nhất 1 lần người xem **phải tự nghĩ**: câu hỏi dừng, đoán lỗi, hoặc bước tự làm.
- [ ] Kết bằng tóm tắt 1–3 ý hoặc câu hỏi ôn, rồi mới CTA.
- [ ] Không dùng "phong cách học" (VAK), "não trái/não phải", "kim tự tháp học tập" — đều không có cơ sở.
