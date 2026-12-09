# Quy tắc nhờ trợ lý AI viết — TODO-4: EAR đối chiếu nhãn `eye` (ngưỡng theo từng clip)

Trợ lý AI: Claude (Claude Code). Code nằm ở `todo4_dms_ear()` và `_ear_clip()` trong `src/kiem_cabin.py`. Bộ thử nằm ở `tests/test_ai_rule.py`.

## Prompt đã gửi (mẫu 4 phần)

> 1. **Dữ liệu vào**
>    - `dms/frames.csv` có các cột clip, frame, face_x1, face_y1, face_x2, face_y2, eye, mouth, head, gaze, can_review. Giá trị eye là open, half, closed hoặc occluded.
>    - `dms/face_points.csv` có các cột clip, frame, group, skeleton, point_id, x, y, occluded, outside. Toạ độ tính bằng pixel ảnh.
>    - Video 30 fps; start/end tính cả hai đầu.
>    - Đã có sẵn `diem_dung_duoc(L, clip, frame)`, trả dict point_id -> (x, y) cho các điểm có toạ độ và không Outside.
>    - Đã có `ear_mat(diem, "mattrai" | "matphai")` và `runs(list_bool)`, trả các đoạn (start, end) liên tiếp.
> 2. **Quy tắc (chép từ guideline Day 21 và Bài 3, không đoán)**
>    - mattrai gồm điểm 14–21 và nằm bên trái ảnh; matphai gồm 22–29.
>    - EAR dùng 6 trên 8 điểm: khoé 14 và 18, cặp đứng (15, 21) và (17, 19). Mắt phải tương ứng 22/26, (23, 29), (25, 27).
>    - Mức mắt mở của clip là trung vị EAR ở các frame eye=open **của chính clip đó**. Xét riêng từng mắt.
>    - Cờ đoạn ≥ 5 frame liên tục có eye=open mà EAR < 45% mức mở.
>    - Không dùng một ngưỡng chung 0,2, vì người đeo kính có EAR lúc mở khoảng 0,21.
> 3. **Kết quả ra**
>    - Mỗi đoạn thêm một dòng `flag("dms", clip, "start-end", "ear_vs_nhan", "cao", "DMS × Bài 3", chi_tiet)` vào `ket-qua/report_CAB-B01.csv`.
>    - Các cột là phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet.
>    - chi_tiet ghi tên mắt, EAR trung bình đoạn, mức mở và câu hỏi "nhãn sai hay điểm sai?".
> 4. **Ràng buộc**
>    - Chỉ dùng thư viện chuẩn (math, statistics, csv) và các hàm sẵn có ở trên.
>    - Mỗi quy tắc dưới 15 dòng. Không đọc ảnh hay video.
>    - Bỏ qua frame thiếu điểm (EAR = None).
>    - Clip có ít hơn 10 frame open đo được thì không đủ căn cứ để lấy trung vị.

Không dán ảnh mặt hay video vào AI. Chỉ đưa tên cột và vài dòng toạ độ của lô mô phỏng.

## Code AI trả về (đã đưa vào script)

```python
def todo4_dms_ear(L):
    for clip, rows in L["frames"].items():
        ears = _ear_clip(L, clip)                                   # [{"mattrai": ear, "matphai": ear}, ...]
        for mat in EAR_DIEM:
            mo = [e[mat] for r, e in zip(rows, ears) if r["eye"] == "open" and e[mat] is not None]
            if len(mo) < 10:
                continue
            muc_mo = statistics.median(mo)
            thap = [r["eye"] == "open" and e[mat] is not None and e[mat] < 0.45 * muc_mo
                    for r, e in zip(rows, ears)]
            for a, b in runs(thap):
                if b - a + 1 >= 5:
                    tb = statistics.mean(ears[i][mat] for i in range(a, b + 1))
                    flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                         f"{mat}: eye=open nhưng EAR {tb:.3f} < 45% mức mở {muc_mo:.3f} — nhãn sai hay điểm sai?")
```

## Thử trước khi tin

Chạy `python -m unittest tests.test_ai_rule -v`. Dữ liệu là clip giả lập 120 frame, chỉ có 16 điểm mắt được dựng để EAR đúng giá trị cần thử.

| Bộ thử | Ca | Kỳ vọng | Kết quả |
|---|---|---|---|
| 5 SAI | `sai_1` open 40-49, EAR 0,05 · `sai_2` open đúng 5 frame 10-14 (biên dưới) · `sai_3` người đeo kính (mở 0,21) nhắm 60-75 · `sai_4` đoạn chạm cuối clip 100-119 · `sai_5` EAR 0,13 < 45% × 0,30 = 0,135 (sát ngưỡng) | 5 đoạn | **5 đoạn**, đúng vị trí. Mỗi đoạn có 2 dòng (mattrai, matphai), tổng 10 dòng cờ |
| 5 ĐÚNG | `dung_1` nhắm có nhãn closed · `dung_2` chớp 4 frame (< 5) · `dung_3` đeo kính, EAR mở 0,20 cả clip · `dung_4` híp mắt EAR 0,14 ≥ 0,135 · `dung_5` đoạn half và closed đúng nhãn | 0 cờ | **0 cờ** |

Kiểm thêm trên dữ liệu thật:
- Lô luyện CAB-L01 chỉ ra cờ ở cab_9004 142-159, khớp lỗi CAB-L01-009 (nhan_mat_sai). Clip đeo kính cab_9002 (CAB-L01-005, EAR mở khoảng 0,21) không bị cờ.
- Lô chấm CAB-B01 ra 3 cờ:
  - cab_1004 92-109, hai mắt: mắt nhắm thật, nhãn sai (I-020).
  - cab_1003 154-171, chỉ mattrai: mắt mở, kính bị lóa, điểm sai (I-019).

## Chỗ phải sửa hoặc kiểm lại trong code AI viết
Rule EAR qua cả hai bộ thử ngay lần chạy đầu. Những chỗ dưới đây là điểm nhóm phải tự kiểm, kèm các lần phải sửa code AI ở rule khác trong cùng phiên.

1. **Frame thiếu điểm.** Đã kiểm code có `e[mat] is not None` ở cả bước lấy trung vị và bước cờ. Thiếu điều kiện này thì `None < số` gây `TypeError` khi mắt bị Outside.
2. **Clip ít frame mở.** Đã kiểm có `len(mo) < 10 -> bỏ qua`, vì trung vị lấy từ vài frame không đáng tin.
3. **Xét riêng từng mắt.** Ca lóa kính chỉ làm một mắt có EAR thấp. Nếu lấy trung bình hai mắt thì cab_1003 có EAR trung bình khoảng 0,12, cao hơn 45% × 0,21 ≈ 0,095, và lỗi I-019 sẽ bị bỏ lọt.
4. **Không dùng ngưỡng chung 0,2.** Ngưỡng 45% mức mở và độ dài 5 frame lấy từ guideline. Bộ thử `dung_3` và clip cab_9002 của lô luyện xác nhận người đeo kính không bị cờ.
5. **Sửa code AI ở rule khác, phát hiện khi chạy grader lô luyện:**
   - `su_kien_vs_frame` cờ frame mở ở sự kiện nhắm 6 frame (cab_9004 53). Lỗi này đã có cờ `su_kien_qua_ngan`, nên đã bỏ qua sự kiện quá ngắn. Cũng bỏ qua sự kiện trùng, vì đã có cờ `chong_lan`.
   - `thieu_mat_na` cờ nhầm hai ca:
     - Người bị gán seat sai: mặt nạ nằm trong box người nhưng ghi seat khác.
     - Người bị che ngực: không thể vẽ mặt nạ. Lỗi thật ở đây là belt, đã có cờ `belt_khong_can_cu`.
   - `nhay_diem` dùng tâm skeleton nên cờ nhầm frame đảo trái/phải và frame có một điểm ngoài hộp. Đã đổi sang trung vị dịch chuyển từng điểm và bỏ qua frame đảo.
   - `ghe_tre_khong_tre` cờ cả ghế trẻ em trống, một ca hợp lệ. Đã thêm bước đo tương phản phần trên ghế.
6. Cờ chỉ là câu hỏi. Mỗi đoạn vẫn phải mở frame bằng `python src/xem.py dms <lô> <clip> <frame>` để chọn giữa sửa nhãn và sửa điểm.
