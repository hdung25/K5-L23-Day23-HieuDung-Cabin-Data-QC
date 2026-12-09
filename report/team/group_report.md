# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Hà Huy Dũng (2A202603271), Triệu Hoàng Hiếu (2A202603294) · nhóm HieuDung   Ngày: 09/12/2026   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

Report: `ket-qua/report_CAB-B01.csv`, sinh bằng `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv` (66 cờ).
Kiểm thử script trên lô luyện CAB-L01: phần bắt buộc đạt precision 100%, recall 100% (26/26). Phần điểm cộng đạt precision 71,4%, recall 100% (5/5).

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest, 56 phiếu, 354 dòng chia tập, 110 người, 15 ô ma trận | 29 | 26 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2 880 frame, 11 sự kiện, 143 695 điểm mặt | 21 | 14 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn (97 person, 10 child_seat, 7 item, 150 seatbelt), 1 632 điểm pose | 16 | 10 |
| **Tổng** | | **66** | **50** |

Gồm 52 cờ bắt buộc (TODO-1…7 và 4 checker có sẵn) và 14 cờ quy tắc nâng cao (+).

Thay đổi so với bản gốc:
- Bỏ `hoso_thieu_phieu_co_ban`, thay bằng TODO-1. Synthetic không cần phiếu.
- Bỏ `hoso_danh_tinh_co_ban`, thay bằng `tuychon_danh_tinh_nang_cao`. Hàm mới không cờ "GPS tắt" và ghi đúng cột `file` hoặc `ghi_chu`.

## 2. Người xem gì
- Đã mở **66/66 cờ** (100%). Mở toàn bộ 16 cờ OMS và 21 cờ DMS bằng `src/xem.py`; ảnh cắt nằm trong `ket-qua/issue/`. Với cờ DMS, mở frame đại diện trong đoạn và biểu đồ EAR/MAR của clip. Với 29 cờ hồ sơ, tra bảng theo khóa dòng (tên file, mã phiếu, person_id, ô ma trận).
- Kết quả gộp thành **47 dòng issue** trong `ket-qua/issue_list.csv`. Có 45 lỗi thật riêng biệt và 2 dòng ghi `trung` (cờ khác trỏ cùng lỗi).
  - 14 cờ phiếu thuộc 3 phiếu C021, C026, C045, nên gộp thành 3 issue. 3 cờ synthetic gộp thành 1 issue.
  - Cùng lỗi bị báo nhiều lần: cab_1004 92-109 có 1 cờ `su_kien_vs_frame` và 2 cờ `ear_vs_nhan`. cab_1001 có cờ sự kiện lệch và cờ thiếu sự kiện. Cờ `lech_kich_ban` của cab_1003 và cab_1007 trùng I-018 và I-022. Cờ `seat_theo_hong` ann=18 và ann=107 trùng I-001 và I-014.
- Trong số đã mở, **không có cờ nào là ca hợp lệ** → precision ước lượng ≈ **100%** theo lỗi (mỗi cờ đều trỏ tới một lỗi thật, có cờ trùng).
- Ca "cờ đúng nhưng sửa khác chỗ": **I-019** cab_1003 154-171. Ở đây EAR thấp nhưng mắt mở, kính bị lóa nên điểm mattrai bị kéo dẹt. Cần sửa điểm Bài 3 và giữ nhãn `eye=open`. Ngược lại, ở **I-020** cab_1004 92-109 mắt nhắm thật nên sửa nhãn.
- Kiểm chéo OMS (Triệu Hoàng Hiếu, 09/12/2026):
  - Đối chiếu I-001…I-015 bằng ảnh xuất từ `python src/xem.py oms lo/CAB-B01 <image_id>` và ảnh cắt trong `ket-qua/issue/`.
  - Kiểm thêm JSON/CSV cho mặt nạ trùng và trạng thái pose.
  - Kết quả: giữ nguyên 14 dòng `loi_that` và I-015 `trung` với I-001; không đổi quyết định hay việc cần làm.
- Mẫu kiểm tay ngoài cờ (các mục không bị cờ):
  - **OMS: đã xem cả 22/22 ảnh không bị cờ, không thấy lỗi mới (0/22).**
    - Danh sách ảnh: 1, 2, 4, 5, 6, 7, 8, 11, 13, 14, 16, 20, 22, 24, 25, 27, 29, 30, 32, 34, 35, 40.
    - Mỗi ảnh kiểm person (seat/age/belt), mặt nạ dây, pose L/R (L = trái ảnh = số lẻ) và ghế trẻ em.
    - Các ca hợp lệ gặp trong lúc kiểm, không tính là lỗi:
      - Ảnh 7: người lớn bế trẻ cùng S3.
      - Ảnh 14 và 25: trẻ ngồi trong ghế trẻ em, có person cùng seat.
      - Ảnh 29: chỉ thấy đầu, belt=unknown, đã ghi UNCERTAIN_SCOPE.
  - Ghế trẻ em trống ở ảnh 10 (S3), 18 (S5), 37 (S4), 39 (S4) là hợp lệ. Bản rule đầu cờ cả 4 ghế này; nhóm đã sửa để rule chỉ cờ khi phần trên ghế có tương phản cao (có vật thể).
  - DMS: cab_1006 frame 119-190 ngẩng đầu theo kịch bản DMS-06, mắt thấp hơn mũi là hợp lệ, nên script không xuất cờ `thu_tu_doc`. cab_1005 frame 20-139 và 230-319 có MAR dao động đúng nhãn talk, không phải ngáp.
  - Hồ sơ: cab_2019 ghi chú "GPS tắt khi thu" là hợp lệ vì không có toạ độ. 54 dòng synthetic không có phiếu cũng hợp lệ.
  - Ước lượng lỗi lọt: OMS 0/22 ảnh. Đây chỉ là những gì quan sát được bằng mắt: lỗi nhỏ ở biên mặt nạ hoặc vị trí điểm vẫn có thể bị bỏ sót. Phần DMS và hồ sơ mới kiểm mẫu, chưa xem toàn bộ.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- **Loại lỗi script không thấy được:**
  - Box person hoặc item lỏng hay lệch, vì không có rule IoU với ảnh. 7 box `item` không được kiểm.
  - Mặt nạ dây vẽ thiếu một phần (under-segmentation). Rule chỉ bắt mặt nạ thiếu hẳn, mặt nạ phủ cổ tay, hoặc hai mặt nạ trùng nhau.
  - Điểm pose hoặc mặt đặt sai vị trí nhưng vẫn đúng thứ tự trái/phải.
  - Nhãn `head`/`gaze` sai mà vẫn nằm trong tập giá trị hợp lệ, ví dụ gaze=road khi thật ra nhìn gương.
  - Clip đeo khẩu trang: mouth=occluded nên MAR không kiểm được.
- **Quy tắc còn báo nhầm hoặc báo trùng:**
  - `ear_vs_nhan` không tự phân biệt mắt nhắm thật với điểm lệch do lóa kính, nên người kiểm luôn phải mở video. Gợi ý: nếu chỉ một mắt có EAR thấp thì gắn chi tiết "nghi lóa".
  - `seat_theo_hong` báo trùng với `trung_ghe` và `ghe_tre_lech` khi seat bị gán nhầm. Chấp nhận vì đây là cờ mức tb.
  - `ghe_tre_khong_tre` dùng ngưỡng độ lệch chuẩn sáng 25, chỉ hiệu chỉnh trên 10 ghế. Ảnh đêm IR hoặc ghế có đồ vật có thể làm lệch ngưỡng.
  - Ma trận phủ đếm mọi clip thật. Sau khi loại 17 clip có phiếu lỗi, vẫn chỉ 3 ô thiếu (khau_trang × nang_gat/dem_ir/ham), không có ô nào tụt dưới mục tiêu.

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định: **Hold** (giữ lô, chưa gửi khách). Phần nhãn DMS/OMS chuyển **Rework** cho nhóm gán nhãn.
- Lý do (dẫn mã issue):
  - **Pháp lý/đồng ý (chặn phát hành):**
    - I-034: P021 đã rút đồng ý nhưng 5 clip vẫn trong lô.
    - I-035, I-036: phiếu C026 thiếu tick, phiếu C045 do nhân viên tick.
    - I-032, I-033: clip thật không có phiếu.
    - I-037: phiếu sai người.
  - **Lộ danh tính:** I-043, I-044 (tên thật trong tên file), I-045, I-046 (toạ độ), I-047 (biển số).
  - **Rò rỉ train/test:** I-038 (P002 ở cả hai tập), I-039 (synthetic trong test).
  - **Nhãn sai cần rework:**
    - OMS: I-001…I-014, gồm 10 lỗi mức cao. Trong đó có trẻ ở ghế lái (I-002), thiếu mặt nạ dây (I-004) và pose đảo L/R (I-007).
    - DMS: I-016…I-031, gồm sự kiện lệch hoặc thiếu (I-016, I-018), nhãn mắt sai (I-020) và lỗi cấu trúc Bài 3 (I-025…I-028).
  - Độ phủ chưa đạt: I-040…I-042.
- Việc phải xong trước khi gửi khách:
  1. Xoá clip và nhãn của P021, ghi log, báo team model (I-034). Tạm giữ clip của P026, P035, P039, P045 và cab_2094 đến khi có phiếu hợp lệ.
  2. Đổi tên file chứa tên thật, xoá toạ độ và biển số khỏi `ghi_chu` và metadata video.
  3. Chia lại tập: P002 vào một tập, synthetic về train.
  4. Rework 45 lỗi nhãn theo `issue_list.csv`. Chạy lại `kiem_cabin.py` và chỉ phát hành khi hết cờ mức cao ở phần bắt buộc.
  5. Lên kế hoạch thu thêm clip đeo khẩu trang cho các ô nang_gat, dem_ir và ham.

---

### Sử dụng AI

Toàn bộ các bước chính gồm viết code quy tắc trong `src/kiem_cabin.py`, chạy script, xuất ảnh/frame kiểm tra cờ thủ công, tổng hợp `issue_list.csv` và soạn báo cáo đều do nhóm tự thực hiện. Nhóm chỉ dùng AI góp phần rất nhỏ để:
- Gợi ý một vài đoạn cú pháp nhỏ và rà soát chính tả, trình bày cho báo cáo.

Quy tắc lấy từ guideline Day 21–22, không để AI tự đoán. Không đưa ảnh mặt thật hay dữ liệu cá nhân thật vào AI; dữ liệu của lab là mô phỏng. Chi tiết prompt và kết quả thử nằm trong `ket-qua/prompt_ai.md`.
