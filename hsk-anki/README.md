# HSK 3.0 · Thẻ nhớ

Ứng dụng thẻ nhớ kiểu Anki cho toàn bộ từ vựng HSK 3.0, từ cấp 1 đến 7–9. Mỗi từ có nghĩa tiếng Việt, âm Hán Việt và pinyin tô màu theo thanh điệu. Kèm 7 bộ chuyên đề gồm ngôn ngữ ngoại giao, lời nịnh và xã giao, tâm lý và thao túng (học để nhận diện và phòng thủ), thể diện và mưu lược, ví von và yết hậu ngữ, từ lóng mạng, đàm phán và bán hàng.

## Mở ứng dụng

- `hsk-anki-offline.html`: một tệp duy nhất, đã nhúng sẵn dữ liệu. Tải về rồi mở bằng trình duyệt, không cần mạng.
- `index.html` cùng `hsk.json` và `topics.json`: bản đọc dữ liệu từ tệp riêng, dùng cho artifact trên Claude hoặc GitHub Pages. Mở trực tiếp từ ổ đĩa (`file://`) sẽ không tải được dữ liệu, nên khi mở trên máy hãy dùng bản offline.

## Bộ thẻ

Số thẻ mỗi cấp (mỗi cách viết là một thẻ):

| Chuẩn | HSK 1 | HSK 2 | HSK 3 | HSK 4 | HSK 5 | HSK 6 | HSK 7–9 | Ngoài chuẩn |
|---|---|---|---|---|---|---|---|---|
| Đề cương thi 2025 (mặc định) | 294 | 197 | 487 | 972 | 1.547 | 1.684 | 4.876 | 1.273 |
| Tiêu chuẩn GF 0025-2021 | 506 | 750 | 953 | 972 | 1.059 | 1.123 | 5.606 | 361 |

- Đổi chuẩn trong **Tùy chọn**. Tiến độ gắn với từng từ nên đổi chuẩn không làm mất tiến độ.
- Cấp nào có hơn 800 từ được chia thành các phần khoảng 600 từ, xếp theo tần suất (phần 1 thông dụng nhất).
- Từ chỉ có ở chuẩn kia nằm trong bộ "Chỉ có trong chuẩn …".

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
python3 build/build_html.py hsk.json topics.json .
```

Mỗi bộ chuyên đề là một tệp `build/chuyen_de_*.txt`, mỗi dòng có dạng `Hán tự|pinyin|nghĩa|ghi chú|ví dụ|dịch ví dụ`.

## Nguồn dữ liệu

| Nguồn | Dùng cho | Giấy phép |
|---|---|---|
| [complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) | Danh sách từ HSK 3.0 bản 2021 và 2025 | MIT |
| [CVDICT](https://github.com/ph0ngp/CVDICT) | Nghĩa tiếng Việt, dịch từ CC-CEDICT | CC BY-SA 4.0 |
| [hanviet-pinyin-wordlist](https://github.com/ph0ngp/hanviet-pinyin-wordlist) | Âm Hán Việt | MIT |

Nghĩa tiếng Việt của CVDICT là bản dịch máy đã qua rà soát, nên vẫn có thể còn chỗ chưa sát. Thấy nghĩa chưa đúng thì sửa ngay trong thẻ bằng phím E.
