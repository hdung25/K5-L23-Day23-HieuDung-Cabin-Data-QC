"""Thử quy tắc TODO-4 (EAR theo từng clip) trước khi tin — kèm ket-qua/prompt_ai.md.

Dữ liệu giả lập, không có ảnh: mỗi frame chỉ có 16 điểm mắt (14–29) dựng sao cho EAR = giá trị mong muốn.
  - Bộ SAI: 5 đoạn eye=open nhưng EAR thấp (>= 5 frame)       -> phải ra đúng 5 cờ ear_vs_nhan.
  - Bộ ĐÚNG: 5 ca hợp lệ (nhắm có nhãn closed, chớp 3 frame, người đeo kính EAR mở 0,20, ...) -> 0 cờ.
Chạy: python -m unittest tests.test_ai_rule -v
"""
import sys
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kiem_cabin as qc


def diem_mat(cx, cy, ear, rong=40.0):
    """8 điểm của một mắt (khoé trái ảnh, mí trên, khoé phải, mí dưới) có EAR = ear."""
    h = ear * rong / 2                     # EAR = (d1 + d2) / (2 * rong), d1 = d2 = 2h
    x0, x1 = cx - rong / 2, cx + rong / 2
    return [(x0, cy), (cx - 10, cy - h), (cx, cy - h), (cx + 10, cy - h),
            (x1, cy), (cx + 10, cy + h), (cx, cy + h), (cx - 10, cy + h)]


def lam_clip(ten, n, ear_mo, doan):
    """doan: list (start, end, ear, eye_label). Ngoài đoạn: eye=open, EAR = ear_mo."""
    frames, diem = [], defaultdict(list)
    for f in range(n):
        ear, eye = ear_mo, "open"
        for s, t, e, lb in doan:
            if s <= f <= t:
                ear, eye = e, lb
        frames.append({"clip": ten, "frame": str(f), "eye": eye})
        for base, cx in ((14, 580.0), (22, 700.0)):          # mattrai bên trái ảnh, matphai bên phải
            for k, (x, y) in enumerate(diem_mat(cx, 350.0, ear)):
                diem[(ten, f)].append({"point_id": str(base + k), "x": f"{x:.2f}", "y": f"{y:.2f}", "outside": "0"})
    return frames, diem


def chay(clips):
    L = {"frames": {}, "diem": defaultdict(list)}
    for ten, n, ear_mo, doan in clips:
        fr, d = lam_clip(ten, n, ear_mo, doan)
        L["frames"][ten] = fr
        L["diem"].update(d)
    with patch.object(qc, "FLAGS", []):
        qc.todo4_dms_ear(L)
        return list(qc.FLAGS)


class AiRuleEarTest(unittest.TestCase):
    def test_5_ca_sai_ra_5_co(self):
        flags = chay([
            ("sai_1", 120, 0.30, [(40, 49, 0.05, "open")]),                 # nhãn open khi mắt nhắm 10 frame
            ("sai_2", 120, 0.30, [(10, 14, 0.10, "open")]),                 # đúng 5 frame (biên dưới)
            ("sai_3", 120, 0.21, [(60, 75, 0.06, "open")]),                 # người đeo kính, mắt nhắm thật
            ("sai_4", 120, 0.30, [(100, 119, 0.12, "open")]),               # đoạn chạm cuối clip
            ("sai_5", 120, 0.30, [(30, 40, 0.13, "open")]),                 # 0,13 < 45% × 0,30 = 0,135
        ])
        self.assertEqual({f["quy_tac"] for f in flags}, {"ear_vs_nhan"})
        # mỗi clip 1 đoạn × 2 mắt -> gộp theo (clip, vi_tri) phải đủ 5 đoạn
        self.assertEqual(sorted({(f["doi_tuong"], f["vi_tri"]) for f in flags}),
                         [("sai_1", "40-49"), ("sai_2", "10-14"), ("sai_3", "60-75"),
                          ("sai_4", "100-119"), ("sai_5", "30-40")])

    def test_5_ca_dung_ra_0_co(self):
        flags = chay([
            ("dung_1", 120, 0.30, [(40, 60, 0.05, "closed")]),              # nhắm mắt có nhãn closed
            ("dung_2", 120, 0.30, [(10, 13, 0.05, "open")]),                # chớp 4 frame < 5 frame
            ("dung_3", 120, 0.20, []),                                      # đeo kính: EAR mở 0,20 (< 0,2 chung)
            ("dung_4", 120, 0.30, [(50, 70, 0.14, "open")]),                # 0,14 >= 45% × 0,30: hơi híp
            ("dung_5", 120, 0.30, [(20, 35, 0.15, "half"), (80, 90, 0.04, "closed")]),
        ])
        self.assertEqual(flags, [])


if __name__ == "__main__":
    unittest.main()
