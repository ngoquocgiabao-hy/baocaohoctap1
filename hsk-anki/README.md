# HSK 3.0 · Thẻ nhớ

Ứng dụng thẻ nhớ kiểu Anki cho toàn bộ từ vựng HSK 3.0, từ cấp 1 đến 7–9. Mỗi từ có nghĩa tiếng Việt, âm Hán Việt và pinyin tô màu theo thanh điệu. Lật thẻ ra, mỗi từ có thêm một câu ví dụ đặt trong tình huống cụ thể, kèm pinyin và bản dịch. Kèm 7 bộ chuyên đề gồm ngôn ngữ ngoại giao, lời nịnh và xã giao, tâm lý và thao túng (học để nhận diện và phòng thủ), thể diện và mưu lược, ví von và yết hậu ngữ, từ lóng mạng, đàm phán và bán hàng.

## Mở ứng dụng

- `hsk-anki-offline.html`: một tệp duy nhất, đã nhúng sẵn dữ liệu. Tải về rồi mở bằng trình duyệt, không cần mạng.
- `index.html` cùng `hsk.json`, `topics.json` và `vd.json` (câu ví dụ, tải ngầm sau khi mở app): bản đọc dữ liệu từ tệp riêng, dùng cho artifact trên Claude hoặc GitHub Pages. Mở trực tiếp từ ổ đĩa (`file://`) sẽ không tải được dữ liệu, nên khi mở trên máy hãy dùng bản offline.

## Bộ thẻ

Số thẻ mỗi cấp (mỗi cách viết là một thẻ):

| Chuẩn | HSK 1 | HSK 2 | HSK 3 | HSK 4 | HSK 5 | HSK 6 | HSK 7–9 | Ngoài chuẩn |
|---|---|---|---|---|---|---|---|---|
| Đề cương thi 2025 (mặc định) | 294 | 197 | 487 | 972 | 1.547 | 1.684 | 4.876 | 1.273 |
| Tiêu chuẩn GF 0025-2021 | 506 | 750 | 953 | 972 | 1.059 | 1.123 | 5.606 | 361 |

- Đổi chuẩn trong **Tùy chọn**. Tiến độ gắn với từng từ nên đổi chuẩn không làm mất tiến độ.
- Cấp nào có hơn 800 từ được chia thành các phần khoảng 600 từ, xếp theo tần suất (phần 1 thông dụng nhất).
- Từ chỉ có ở chuẩn kia nằm trong bộ "Chỉ có trong chuẩn …".

## Câu ví dụ

Mặt sau của mọi thẻ (11.330 từ HSK và 576 mục chuyên đề) có một khối ví dụ gồm:

- **Tình huống**: ví dụ ở nhà hàng, khách sạn, công sở, đàm phán, họp báo.
- **Câu tiếng Trung**, từ đang học được tô đậm; bấm loa để nghe cả câu.
- **Pinyin của cả câu**, ghép theo từ. Có thể tắt trong Tùy chọn (*Hiện pinyin dưới câu ví dụ*).
- **Bản dịch tiếng Việt**.

Câu ví dụ do AI viết theo nghĩa của từng từ rồi được kiểm tra tự động: câu phải chứa đúng từ đó, dùng dấu câu tiếng Trung, và từ nhiều âm đọc phải ghi rõ âm dùng trong câu. Pinyin của câu được sinh bằng chương trình. Âm của từ đang học lấy từ dữ liệu HSK. Tên người và địa danh chỉ được viết hoa khi bản dịch tiếng Việt cũng viết hoa (Hà Nội → Hénèi). Vì vậy đôi chỗ vẫn có thể chưa chuẩn. Thấy sai thì bấm **E** để sửa câu, pinyin, bản dịch hoặc tình huống. Nút *Gợi ý* sẽ tạo lại pinyin cho câu vừa sửa.

Thẻ tự thêm cũng có thể kèm câu ví dụ: điền ở màn **Thêm**, hoặc thêm hàng loạt theo dạng `Hán tự | pinyin | nghĩa | ghi chú | câu ví dụ | dịch ví dụ`. Pinyin của câu được gợi ý tự động.

## Lịch ôn

Dùng thuật toán SM-2 như Anki:

- Bước học 1 phút và 10 phút. Tốt nghiệp sau 1 ngày; bấm Dễ thì 4 ngày.
- Độ dễ khởi đầu 250%. Thưởng Dễ 130%, hệ số Khó 120%.
- Quên thẻ thì học lại sau 10 phút. Quên 8 lần thẻ bị gắn nhãn khó nhớ.
- Mỗi bộ mặc định 20 thẻ mới và tối đa 200 lượt ôn mỗi ngày. Ngày mới bắt đầu lúc 4 giờ sáng.

Mỗi bộ có tùy chọn riêng: kiểu thẻ Hán→Việt, Việt→Hán hoặc cả hai; thứ tự; các bước học.

Phím tắt:

| Phím | Tác dụng |
|---|---|
| Cách | Lật thẻ, rồi chấm Được |
| 1 / 2 / 3 / 4 | Lại / Khó / Được / Dễ |
| R | Đọc |
| Z | Hoàn tác |
| E | Sửa thẻ |
| M | Đánh dấu |
| − | Chôn đến mai |
| @ | Tạm ngưng |

## Dựng lại dữ liệu

```bash
python3 build/build_data.py <DATA_DIR> hsk.json        # cần complete.min.json, CVDICT.u8, hanviet.csv
python3 build/build_topics.py <DATA_DIR> topics.json   # cần pypinyin, opencc-python-reimplemented
python3 build/build_examples.py hsk.json topics.json build/vi_du vd.json <DATA_DIR>   # cần thêm jieba
python3 build/build_html.py hsk.json topics.json vd.json .
```

- Mỗi bộ chuyên đề là một tệp `build/chuyen_de_*.txt`. Mỗi dòng có dạng `Hán tự|pinyin|nghĩa|ghi chú|ví dụ|dịch ví dụ|tình huống`.
- Câu ví dụ cho từ HSK nằm trong `build/vi_du/*.tsv`. Mỗi dòng gồm `từ`, `tình huống`, `câu`, `dịch` và, với từ nhiều âm, `âm đọc trong câu`, ngăn nhau bằng Tab.
- Không có jieba thì `build_examples.py` vẫn chạy được, nhưng tách từ theo kiểu khớp dài nhất nên pinyin kém chính xác hơn.

## Nguồn dữ liệu

| Nguồn | Dùng cho | Giấy phép |
|---|---|---|
| [complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) | Danh sách từ HSK 3.0 bản 2021 và 2025 | MIT |
| [CVDICT](https://github.com/ph0ngp/CVDICT) | Nghĩa tiếng Việt, dịch từ CC-CEDICT | CC BY-SA 4.0 |
| [hanviet-pinyin-wordlist](https://github.com/ph0ngp/hanviet-pinyin-wordlist) | Âm Hán Việt | MIT |
| [pypinyin](https://github.com/mozillazg/python-pinyin), [jieba](https://github.com/fxsjy/jieba) | Pinyin và tách từ cho câu ví dụ (chỉ dùng lúc dựng) | MIT |

Nghĩa tiếng Việt của CVDICT là bản dịch máy đã qua rà soát, nên vẫn có thể còn chỗ chưa sát. Thấy nghĩa chưa đúng thì sửa ngay trong thẻ bằng phím E.
