# Phong cách: Talking-head hỏi đáp (Bí kíp 4/4 Offer Big4)

Nguồn: https://drive.google.com/file/d/1PHV4I6_wGnTZOfpD5JRPanrgVz-C0ddj/view

> Lấy **cách dựng**, không lấy tài sản (nhạc, hình, nhân vật, logo, chữ) của video mẫu. Màu và font luôn quy về brand kit.

## 1. Số liệu đo được (vagent.stylepack)

| Video | Khung | Thời lượng | Số cú máy | Dài TB | Trung vị | Cắt/phút | Tempo | Cắt trúng nhịp (ngẫu nhiên) |
|---|---|---|---|---|---|---|---|---|
| Bi kip 4-4 Offer Big4 - anh Kien 9x16.mp4 | 1080:1920 | 131.7s | 18 | 7.32s | 6.37s | 7.7 | 112.3 | 53% (30%) |

- Chuyển động máy: tĩnh 61%, rung tay 28%, đẩy vào 6%, kéo ra 6%
- Chuyển cảnh: cắt 94%, loé trắng 6%
- Cỡ cảnh: trung cận 94%, không người 6%
- Độ sáng TB: 0.52 · bão hoà TB: 0.27
- Chi tiết từng cú máy: `shots.csv` · ảnh mẫu: `refs/` · bảng ảnh: `contact_*.jpg`

## 2. Gợi ý quy đổi sang preset (máy tính, cần Claude duyệt lại)

```yaml
pacing: {avg_shot_s: 7.32, cuts_per_min: 7.7}
defaults:
  camera: [drift, handheld]
  transition: [flash]
  cut_on_beat: false   # cắt trúng nhịp 53% so với ngẫu nhiên 30%
```

## 3. Phân tích định tính (Claude, từ refs/ + contact)

- **Hook 3 giây đầu**: chữ khổng lồ đỏ "ACCA?" nằm **sau người** + thẻ "CÂU HỎI #1" hiện ngay giây đầu; khung trung cận, người đứng giữa.
- **Cấu trúc kịch bản**: dạng **hỏi – đáp 4 câu** (CÂU HỎI #1…#4, mỗi câu 20–30 s) → chốt "4/4 OFFER BIG4" + 4 logo Big4 → end card trắng
  logo + nút CTA "Inbox nhận tư vấn lộ trình & sửa CV 1-1" có con trỏ bấm. Mỗi câu hỏi mở bằng 1 từ khoá to sau người (TRÁI NGÀNH?, TIẾNG ANH?, CV).
- **Chữ trên hình**: Montserrat Black in hoa, đỏ đậm/hồng neon, rất to (60–70% bề ngang), nằm 1/3 trên, sau người.
  Thẻ câu hỏi: nền trắng, viền đỏ, nhãn đỏ "CÂU HỎI #n" góc trên trái, đặt 1/3 dưới bên trái.
  Phụ đề: chữ trắng đậm trong hộp tối bo góc, 1–2 dòng, từ khoá tô cam/vàng, ở khoảng 62–68% chiều cao.
- **Đồ hoạ / B-roll**: cứ ~4–6 s một lớp: nhãn ghép "Tài chính + Kế toán", nhãn hồng 1 dòng ("Kiến thức cô đọng · Bám sát đề thi"),
  ảnh chứng minh chia khung trên (slide bài giảng, ảnh CV) chiếm nửa trên, hàng logo Big4 rơi vào. Không cắt sang B-roll toàn màn hình.
- **Ánh sáng & màu**: văn phòng sáng tự nhiên, tông trung tính ấm, bão hoà thấp (0,27) → màu brand đỏ/hồng nổi bật; không look điện ảnh.
- **Âm thanh**: lời nói là chính, nhạc nền nhẹ ~112 BPM ở dưới; SFX pop khi thẻ/nhãn hiện.
- **Điều làm nên chất riêng**: (1) từ khoá khổng lồ sau người mở mỗi câu hỏi; (2) thẻ câu hỏi đánh số tạo cảm giác "series";
  (3) bằng chứng (slide, CV, logo) chèn nửa khung trên trong khi người vẫn nói.

### Quy đổi sang beats `vagent.reel`
```yaml
beats:
  - {at: "start+0.2", do: behind, text: "ACCA?"}                       # mỗi câu hỏi: 1 behind từ khoá
  - {at: "start+0.3", do: question, n: 1, text: "Bạn học ĐH & làm Assignment có theo nổi ACCA?"}
  - {at: "<lời>", do: chips, items: ["Tài chính", "Kế toán"]}
  - {at: "<lời>", do: popup, text: "Kiến thức cô đọng · Bám sát đề thi"}
  - {at: "<lời>", do: image, file: slide.png}                           # bằng chứng nửa khung trên
  - {at: "Big4", do: logos, files: [...], title: "4/4 OFFER BIG4"}
outro: {cta: "Inbox nhận tư vấn lộ trình & sửa CV 1-1"}
captions: {style: brand}
music: {style: corporate, gain: -24}
```

## 4. Checklist khi dựng demo (10–15 giây) theo phong cách này

- [ ] Độ dài cú máy gần mức trung vị đo được; cú máy đầu ≤ hook
- [ ] Chuyển động máy và chuyển cảnh theo tỉ lệ ở mục 1
- [ ] Chữ/đồ hoạ đúng vị trí và nhịp như refs/
- [ ] Màu chỉ trong brand kit; font brand
- [ ] So từng khung demo với ảnh cùng vị trí trong refs/ trước khi giao
