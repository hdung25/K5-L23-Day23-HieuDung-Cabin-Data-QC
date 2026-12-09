# Nhóm Day 23 · Cabin Data QC

- Tên nhóm: HieuDung
- Level/lớp: (điền Level/lớp Coach công bố)
- URL fork public: https://github.com/hdung25/K5-L23-Day23-HieuDung-Cabin-Data-QC

| MSSV | Họ và tên | Phần việc | Người kiểm chéo |
| --- | --- | --- | --- |
| 2A202603271 | Hà Huy Dũng | TODO-1…7 và quy tắc (+) trong `src/kiem_cabin.py`; xác nhận cờ hồ sơ và DMS (I-016…I-047); Ô 4; quy tắc nhờ AI | Triệu Hoàng Hiếu |
| 2A202603294 | Triệu Hoàng Hiếu | Kiểm chéo 15 issue OMS (I-001…I-015); kiểm tay mẫu ngoài cờ (22 ảnh OMS không bị cờ); soát fork trước khi nộp | Hà Huy Dũng |

| Việc | Người phụ trách | Bằng chứng |
| --- | --- | --- |
| Setup và tích hợp script | Hà Huy Dũng | `src/kiem_cabin.py`, `tests/test_ai_rule.py`. Lô luyện: precision 100%, recall 100% bắt buộc (`python src/cham_report.py r_luyen.csv luyen/dap_an_CAB-L01.csv`) |
| Đối chiếu cờ DMS, OMS và hồ sơ | Dũng (hồ sơ, DMS) · Hiếu (OMS) | `ket-qua/issue_list.csv` (47 dòng, cột `nguoi_xu_ly`), ảnh cắt trong `ket-qua/issue/` |
| Tổng hợp Ô 4 và quyết định lô | Hà Huy Dũng, Hiếu bổ sung mục 2 (mẫu ngoài cờ) | `report/team/group_report.md`, quyết định Hold + Rework nhãn |
| Soát fork và hồ sơ nộp | Triệu Hoàng Hiếu | `ket-qua/report_CAB-B01.csv` sinh lại khớp bản nộp, `git status --short` sạch trước khi push |
