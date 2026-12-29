# Mascot Uni diễn hoạt (`UniScene`)

Uni được cắt từ hình gốc trong `brands/unigroup/mascot` thành bộ phận có khớp. **Không vẽ lại mặt, tóc, áo.** Logo trên áo đổi theo thương hiệu con.
Dùng: `style: uni-giai-dap`, hoặc `python3 -m vagent.new uni-giai-dap-40s "<tiêu đề>"`. Mẫu đầy đủ: `projects/uni-bien-trung-gian-dieu-tiet/project.yaml`.
Cần `pip install skia-python`. Khung nhân vật dựng tạm vào `templates/remotion/public/uni/` (đã gitignore, xoá lúc nào cũng được).

## Khai báo một cảnh
```yaml
- id: an-du
  type: remotion
  narration: "Biến trung gian giống người đưa tin nè. Nhờ tự tin, bài viết tốt hơn."
  params:
    composition: UniScene
    props:
      kicker: 1. Mediator
      title: Biến trung gian
      color: blue                    # red | pink | orange | blue (vai màu của brand)
      acts:
        - { do: dua, face: cuoi, letter: true, from: -0.15, x: 0.5 }   # chạy từ ngoài khung vào giữa, cầm thư
        - { do: an_mung, face: sao, at: "nhờ tự tin" }                 # đổi dáng đúng lúc đọc tới chữ này
      cards:  [{ sub: M, text: Tự tin, x: 0.5, y: 0.31, color: blue, at: "tự tin" }]
      pops:   [{ text: "Có thư nè!", at: 1.0, x: 0.24, y: 0.41 }]
      fx:     [{ type: burst, at: "tốt hơn" }]
```
- `at`: số giây, `"40%"` của cảnh, hoặc **một cụm chữ trong lời dẫn** (sai chữ thì build báo lỗi). Chữ khớp lần xuất hiện đầu tiên.
- `x`, `y`: 0..1 theo khung. `x` trong `acts` khác vị trí cũ thì Uni tự chạy tới đó rồi mới diễn.
- Miệng nhép theo độ lớn giọng và nguyên âm từng chữ. Không có lời dẫn thì đặt `say: "..."` trong props.

## Dáng (`do`)
`dung` `chao` `me` (nắm tay mê tít) `choang` `nghi` `an_mung` `gong` `nhun_vai` `chi_phai` `chi_trai` `van` (vặn núm bên trái) `a_ha` `buon` `thoi_bay` `like` `dua` (giơ thư) `nhan` (nhận thư)

## Nét mặt (`face`)
`vui` `noi` `cuoi` `hao` (hào hứng) `soc` `choang` `nghi` `nghi_trai` `sao` (mắt sao) `khoc` `buon` `tim` (mắt tim) `nhay` (nháy mắt) `co` (gồng) `ngac` `nghiem`

Dáng và nét mặt ghép tự do. Ảnh mẫu: `docs/uni-dang.jpg`; tạo lại: `python3 -m vagent.uni.acting sheet.png`.

## Khác
- `arrows: [{ from: 0, to: 1, at, width, grow: [{ at, width }] }]` nối 2 thẻ theo thứ tự trong `cards`; `grow` làm mũi tên phình hoặc teo.
- `fx.type`: `burst` `rays` `confetti` `hearts` `shake` `wind`, có `dur`. `zoom: [{ at, to: 1.2, x, y }]` máy quay dí vào.
- `cap: true` đội mũ tốt nghiệp · `bigLogo: true` logo lớn ở cảnh cuối · `size` (mặc định 0.5) · `ground` (mặc định 0.7, vị trí chân).

## Luật diễn
1. Uni **làm** hành động của ẩn dụ, không đứng chỉ. Đổi dáng hoặc nét mặt mỗi 1-1,5 giây.
2. Thêm dáng mới trong `vagent/uni/acting.py`: chọn kiểu tay `bent` / `raise` / `like` / `hip` rồi xoay nhẹ (`up` ±20 độ; `fo` tối đa khoảng 36 độ với `bent`). Quá mức là gãy khuỷu.
3. Tay chưa với được lên mặt; muốn ôm má, gõ laptop thì cần hoạ sĩ vẽ thêm hình gốc.

Cách làm tay tham khảo từ [AnimatedDrawings](https://github.com/facebookresearch/AnimatedDrawings) và Pose Animator (lưới uốn theo xương), không chép mã nguồn.
