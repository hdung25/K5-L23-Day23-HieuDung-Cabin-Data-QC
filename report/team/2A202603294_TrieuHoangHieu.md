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
- Ô 5: tệp `local/tu_cham_2A202603294.csv` không đưa lên Git; [thư mục Google Drive lưu bản tự chấm](https://drive.google.com/drive/folders/1q43gxbpXauqIvMjhc_ulFo1Sk6jjJZWX?usp=sharing). Tệp tự chấm vẫn nộp riêng trên LMS theo hướng dẫn.

## Điều rút ra

Qua I-013 (ảnh 38, person #246), điều rút ra là phải xác định seat theo vị trí hông thay vì vị trí đầu. Đầu người nghiêng sang S4 nhưng trung điểm hai điểm hông 12/13 nằm trong vùng S3 của `so_do_ghe.json`. Ảnh toàn cảnh giúp xác định vùng ghế, còn ảnh cắt giúp kiểm vị trí hông; dây #247 cũng được gán S3. Vì vậy, cách xử lý phù hợp là sửa seat của #246 từ S4 về S3.

Khi kiểm một cờ tương tự, cần đối chiếu đồng thời ảnh, pose và sơ đồ ghế trước khi quyết định. Cũng cần kiểm tra cờ có trùng lỗi đã ghi hay không: I-015 và I-001 cùng trỏ tới lỗi seat của #18, nên giữ I-015 là `trung` để tránh đếm thêm một lỗi. Kết quả 0 lỗi mới trong 22 ảnh ngoài cờ chỉ phản ánh lần kiểm này; các lỗi nhỏ về biên mặt nạ hoặc vị trí điểm vẫn có thể bị bỏ sót.

## Sử dụng AI

Việc xem ảnh, đối chiếu nhãn, kiểm chéo cờ và viết báo cáo đều do tôi tự làm thủ công; chỉ dùng AI hỗ trợ một phần rất nhỏ trong việc rà soát câu chữ.
