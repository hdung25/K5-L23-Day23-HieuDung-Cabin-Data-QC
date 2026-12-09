# Báo cáo cá nhân · Day 23

- MSSV: 2A202603294
- Họ và tên: Triệu Hoàng Hiếu
- Tên nhóm: HieuDung

## Phần việc và bằng chứng

- Kiểm chéo 15 issue OMS I-001…I-015 có `nguoi_xu_ly=Hieu` trong [issue_list.csv](../../ket-qua/issue_list.csv). Xuất ảnh bằng `python src/xem.py oms lo/CAB-B01 <image_id>` cho các ảnh 3, 9, 12, 17, 19, 21, 23, 26, 28, 31, 33, 36, 38, 15 và đối chiếu với ảnh cắt trong [ket-qua/issue/](../../ket-qua/issue/).
- Kết quả đối chiếu: giữ nguyên 14 dòng `loi_that`; I-015 trùng I-001 nên không tính thêm lỗi. Kiểm tra kèm nhãn gốc: #180 điểm 14 có cả occluded=1/outside=1; #194 chỉ có 5 điểm Visible; #206 không có skeleton. Không cần sửa quyết định hoặc việc cần làm.
- Kiểm tay đủ 22 ảnh OMS ngoài cờ: 1, 2, 4, 5, 6, 7, 8, 11, 13, 14, 16, 20, 22, 24, 25, 27, 29, 30, 32, 34, 35, 40. Mỗi ảnh kiểm person (seat/age/belt), mặt nạ dây, pose L/R và ghế trẻ em. Chưa phát hiện lỗi mới, không thêm I-048. Tỷ lệ ảnh có lỗi lọt quan sát được là 0/22 (0%); kết quả phụ thuộc khả năng kiểm bằng mắt, không chứng minh dữ liệu hoàn toàn hết lỗi.
- Bổ sung kết quả vào mục 2 của [báo cáo nhóm](group_report.md). Giữ nguyên `src/kiem_cabin.py` và `ket-qua/report_CAB-B01.csv`.
- Soát fork: sinh lại report CAB-B01 vào `tam/r.csv`, đối chiếu bằng `python src/cham_report.py tam/r.csv luyen/dap_an_CAB-L01.csv --submitted ket-qua/report_CAB-B01.csv`. Đáp án CAB-L01 dùng cho lô luyện; số precision/recall khi đưa report CAB-B01 vào lệnh này không dùng để đánh giá lô CAB-B01.
- Có dùng AI hỗ trợ xem ảnh và soạn báo cáo; cần tự đọc lại kết quả trước khi nộp. Ô 5 lưu riêng tại `local/tu_cham_2A202603294.csv`, không đưa lên Git.

## Điều rút ra

Bản nháp có AI hỗ trợ, cần Hiếu tự diễn đạt lại trước khi nộp: I-013 (ảnh 38, person #246) cho thấy không thể lấy vị trí đầu để quyết định seat. Đầu nghiêng về S4 nhưng hông nằm ở S3. Khi so ảnh toàn cảnh với ảnh cắt, hai điểm hông 12/13 và vùng S3 trong `so_do_ghe.json` là căn cứ để sửa seat từ S4 sang S3; dây #247 mang seat S3 cũng phù hợp. Cờ chỉ gợi ý chỗ cần xem, còn quyết định cần dựa vào hông và ngữ cảnh ghế. I-015 là ví dụ khác: cùng lỗi seat ở I-001 bị rule thứ hai báo lại, nên phải gộp để tránh đếm hai lần.
