"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {"thu_muc": lo}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
O_TICK = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")

def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Báo theo từng file của manifest, doi_tuong = tên file, vi_tri = consent_id.
    """
    for r in L["manifest"]:
        if r["source"] != "real":
            continue                                   # synthetic: không có người thật, không cần phiếu
        f, cid = r["file"], r["consent_id"].strip()
        if not cid:
            ghi = f" (ghi_chu: '{r['ghi_chu']}' không thay được phiếu)" if r["ghi_chu"] else ""
            flag("hoso", f, "consent_id", "thieu_phieu", "cao", "Ô 2", f"clip thật của {r['person_id']} không có consent_id{ghi}")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", f, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"{cid} không có trong phieu_dong_y.csv")
            continue
        if p["person_id"] != r["person_id"]:
            flag("hoso", f, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"{cid} là phiếu của {p['person_id']}, clip là của {r['person_id']}")
            continue
        ly_do = [f"thiếu tick {k}" for k in O_TICK if p[k].strip() != "1"]
        if p["nguoi_tick"] != "nguoi_tham_gia":
            ly_do.append(f"nguoi_tick={p['nguoi_tick']} (tick sẵn, không tự nguyện)")
        if p["trang_thai"] == "da_rut":
            ly_do.append(f"đã rút {p['ngay_rut']}".strip())
        if ly_do:
            flag("hoso", f, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    mf = {r["file"]: r for r in L["manifest"]}
    tap_nguoi = defaultdict(lambda: defaultdict(list))   # person -> split -> [file]
    for f, split in L["chia_tap"].items():
        r = mf.get(f)
        if r is None:
            continue
        if r["source"] != "real" and split == "test":
            flag("hoso", f, "split", "synth_trong_test", "cao", "Ô 3", "ảnh synthetic nằm trong tập test (test chỉ dữ liệu thật)")
        if r["source"] == "real":
            tap_nguoi[r["person_id"]][split].append(f)
    for pid, tap in sorted(tap_nguoi.items()):
        if "train" in tap and "test" in tap:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 f"{pid}: train {len(tap['train'])} clip, test {tap['test']}")
    mt = L["muc_tieu"]
    dem = Counter()
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        pk = L["nguoi"].get(r["person_id"], {}).get("phu_kien")
        dem[pk, r["light"]] += 1
    for h in mt["hang"]:
        for c in mt["cot"]:
            if dem[h, c] < mt["muc_tieu_moi_o"]:
                flag("hoso", "ma_tran", f"{h}|{c}", "o_thieu", "tb", "Ô 1",
                     f"{h} × {c}: {dem[h, c]} clip thật < mục tiêu {mt['muc_tieu_moi_o']}")

def _khoang_su_kien(e):
    s, t = int(e["start"]), int(e["end"])
    return min(s, t), max(s, t)

# nhãn frame tương ứng với mỗi sự kiện
NHAN_SU_KIEN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện;
    c) nhãn frame ngoài GIA_TRI (kể cả ô trống) -> gia_tri_khong_hop_le;
    d) hai sự kiện cùng loại chồng nhau -> chong_lan.
    Sự kiện gõ đảo (end < start) đã được dms_bang_su_kien báo; ở đây dùng khoảng đã chuẩn hoá
    để không báo thêm "thiếu sự kiện" giả cho cùng một lỗi.
    """
    for clip, rows in L["frames"].items():
        n = len(rows)
        evs = L["events"].get(clip, [])
        # c) giá trị ngoài tập cho phép
        for k, hop_le in GIA_TRI.items():
            sai = [i for i, r in enumerate(rows) if r[k] not in hop_le]
            for a, b in gop_frame(sai):
                gt = sorted({rows[i][k] or "(trống)" for i in range(a, b + 1)})
                flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "tb", "DMS", f"{k}={','.join(gt)} ngoài {hop_le}")
        # a) sự kiện -> nhãn frame
        for e in evs:
            ten = e["event"]
            if ten not in NHAN_SU_KIEN:
                flag("dms", clip, "", "gia_tri_khong_hop_le", "tb", "DMS", f"dòng {e['row']}: event '{ten}' ngoài {SU_KIEN}")
                continue
            s, t = _khoang_su_kien(e)
            k, v = NHAN_SU_KIEN[ten]
            nhan = [rows[i][k] for i in range(s, min(t, n - 1) + 1)]
            if not nhan:
                continue
            if ten == "eyes_closed":
                if t - s + 1 < SO_FRAME_TOI_THIEU[ten]:
                    continue                           # chớp mắt gán nhầm: đã báo su_kien_qua_ngan
                if any(e2 is not e and e2["event"] == ten and max(s, _khoang_su_kien(e2)[0]) <= min(t, _khoang_su_kien(e2)[1])
                       for e2 in evs):
                    continue                           # sự kiện gán trùng: đã báo chong_lan ở (d)
                mo = [i for i in range(s, min(t, n - 1) + 1) if rows[i]["eye"] == "open"]
                for a, b in gop_frame(mo):
                    flag("dms", clip, f"{a}-{b}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']}: eyes_closed {s}-{t} nhưng eye=open ở {a}-{b}")
            else:
                ti_le = nhan.count(v) / len(nhan)
                if ti_le < 0.5:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']}: {ten} {s}-{t} chỉ {ti_le:.0%} frame {k}={v}")
        # b) nhãn frame -> sự kiện
        for ten, (k, v) in NHAN_SU_KIEN.items():
            for a, b in runs([r[k] == v for r in rows]):
                if b - a + 1 < SO_FRAME_TOI_THIEU[ten]:
                    continue
                phu = max([0] + [min(b, t) - max(a, s) + 1 for s, t in
                                 (_khoang_su_kien(e) for e in evs if e["event"] == ten)])
                if phu < (b - a + 1) / 2:
                    flag("dms", clip, f"{a}-{b}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{k}={v} liên tục {b-a+1} frame, sự kiện {ten} chỉ phủ {max(phu,0)} frame")
        # d) hai sự kiện cùng loại chồng nhau
        for i, e1 in enumerate(evs):
            for e2 in evs[i + 1:]:
                if e1["event"] != e2["event"]:
                    continue
                (s1, t1), (s2, t2) = _khoang_su_kien(e1), _khoang_su_kien(e2)
                if max(s1, s2) <= min(t1, t2):
                    flag("dms", clip, f"{max(s1, s2)}-{min(t1, t2)}", "chong_lan", "cao", "DMS",
                         f"dòng {e1['row']} ({s1}-{t1}) và dòng {e2['row']} ({s2}-{t2}) cùng {e1['event']} chồng nhau")

def _ear_clip(L, clip):
    """list frame -> {"mattrai": ear|None, "matphai": ear|None}"""
    out = []
    for r in L["frames"][clip]:
        d = diem_dung_duoc(L, clip, int(r["frame"]))
        out.append({m: ear_mat(d, m) for m in EAR_DIEM})
    return out

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, rows in L["frames"].items():
        ears = _ear_clip(L, clip)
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

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    loi = defaultdict(list)        # (clip, quy_tac, chi_tiet) -> [frame]
    for clip, rows in L["frames"].items():
        for r in rows:
            fr = int(r["frame"])
            pts = L["diem"][(clip, fr)]
            theo_group = defaultdict(list)
            for p in pts:
                theo_group[p["group"]].append(p)
            for g, ps in theo_group.items():
                dem = Counter(int(p["point_id"]) for p in ps)
                lap = sorted(i for i, c in dem.items() if c > 1)
                if lap:
                    thieu = sorted(set(range(50)) - set(dem))
                    loi[clip, "trung_point_id", f"group {g}: Point ID {lap} lặp, thiếu {thieu}"].append(fr)
            co = {int(p["point_id"]) for p in pts}
            for sk, ids in SKELETON.items():
                if not co & set(ids):
                    loi[clip, "thieu_skeleton", f"skeleton {sk} không có điểm nào"].append(fr)
            for p in pts:
                if p["occluded"] == "1" and p["outside"] == "1":
                    loi[clip, "occ_va_out", f"điểm {p['point_id']} vừa Occluded vừa Outside"].append(fr)
            xy = defaultdict(list)
            for p in pts:
                if p["x"] != "" and p["outside"] == "0":
                    xy[p["skeleton"]].append(float(p["x"]))
            for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                if xy[trai] and xy[phai] and statistics.mean(xy[trai]) >= statistics.mean(xy[phai]):
                    loi[clip, "dao_trai_phai", f"{trai}/{phai} đảo (trái/phải tính theo ảnh)"].append(fr)
    for (clip, qt, ct), frs in loi.items():
        for a, b in gop_frame(frs):
            flag("dms", clip, f"{a}-{b}", qt, "cao" if qt != "occ_va_out" else "tb", "Bài 3", ct)

def _trong_poly(x, y, poly):
    """Ray casting: (x, y) có nằm trong polygon [x1, y1, x2, y2, ...] không."""
    pts = list(zip(poly[0::2], poly[1::2]))
    trong = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            trong = not trong
    return trong

def _mat_na(a, w, h):
    """COCO polygon -> mảng bool (h, w)."""
    import numpy as np
    from PIL import Image, ImageDraw
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for poly in a.get("segmentation") or []:
        if len(poly) >= 6:
            dr.polygon([(poly[i], poly[i + 1]) for i in range(0, len(poly), 2)], fill=1)
    return np.array(im, dtype=bool)

def _visible(p):
    return p is not None and p["x"] != "" and p["occluded"] == "0" and p["outside"] == "0"

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    """
    ten = L["ten_lop"]
    kich_thuoc = {im["id"]: (im["width"], im["height"]) for im in L["coco"]["images"]}
    for img, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        belts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        cheo = defaultdict(list)
        for b in belts:
            if b.get("attributes", {}).get("part") == "diagonal":
                cheo[b.get("attributes", {}).get("seat")].append(b)
        def co_mat_na(p):
            if cheo.get(p.get("attributes", {}).get("seat")):
                return True
            px, py, pw, ph = p["bbox"]
            return any(px <= b["bbox"][0] + b["bbox"][2] / 2 <= px + pw and py <= b["bbox"][1] + b["bbox"][3] / 2 <= py + ph
                       for bs in cheo.values() for b in bs)
        for p in persons:
            at = p.get("attributes", {})
            pose = L["pose"].get(p["id"], {})
            vai_bi_che = pose and not any(_visible(pose.get(k)) for k in (6, 7))
            if vai_bi_che:
                continue                               # ngực bị che: không vẽ được mặt nạ -> xem belt_khong_can_cu
            if at.get("belt") == "fastened" and not co_mat_na(p):
                flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"{at.get('seat')} belt=fastened nhưng không có mặt nạ diagonal")
        for b in belts:
            if b.get("attributes", {}).get("part") != "diagonal":
                continue
            for p in persons:
                pose = L["pose"].get(p["id"], {})
                for k in (10, 11):
                    q = pose.get(k)
                    if _visible(q) and any(_trong_poly(float(q["x"]), float(q["y"]), poly)
                                           for poly in b.get("segmentation") or []):
                        flag("oms", img, f"ann={b['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay {k} Visible ({q['x']},{q['y']}) nằm trong mặt nạ dây chéo {b['attributes'].get('seat')}")
                        break
        if len(belts) > 1:
            w, h = kich_thuoc[img]
            mn = {b["id"]: _mat_na(b, w, h) for b in belts}
            for i, b1 in enumerate(belts):
                for b2 in belts[i + 1:]:
                    m1, m2 = mn[b1["id"]], mn[b2["id"]]
                    nho = min(m1.sum(), m2.sum())
                    if nho and (m1 & m2).sum() / nho > 0.30:
                        flag("oms", img, f"ann={b1['id']};{b2['id']}", "mat_na_trung", "cao", "Bài 2",
                             f"hai mặt nạ trùng {(m1 & m2).sum() / nho:.0%} diện tích mặt nạ nhỏ hơn")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for p in anns:
            if ten[p["category_id"]] != "person":
                continue
            ann = f"ann={p['id']}"
            pose = L["pose"].get(p["id"])
            if not pose:
                flag("oms", img, ann, "thieu_pose", "cao", "Bài 4", f"person {p['attributes'].get('seat')} không có skeleton pose")
                continue
            oo = sorted(k for k, q in pose.items() if q["occluded"] == "1" and q["outside"] == "1")
            if oo:
                flag("oms", img, ann, "pose_occ_out", "cao", "Bài 4", f"điểm {oo} vừa Occluded vừa Outside")
            vis = [k for k, q in pose.items() if _visible(q)]
            scope = {q["scope"] for q in pose.values() if q.get("scope")}
            if len(vis) < NGUONG_POSE_VISIBLE and "UNCERTAIN_SCOPE" not in scope and set(vis) & set(MOC_DAU):
                flag("oms", img, ann, "pose_thieu_scope", "cao", "Bài 4",
                     f"chỉ {len(vis)}/17 điểm Visible mà không ghi UNCERTAIN_SCOPE")
            def x(k):
                q = pose.get(k)
                return float(q["x"]) if q is not None and q["x"] != "" and q["outside"] == "0" else None
            dao = [f"{l}/{r}" for r, l in ((6, 7), (12, 13))
                   if x(l) is not None and x(r) is not None and x(l) >= x(r)]
            if dao:
                flag("oms", img, ann, "pose_dao_lr", "cao", "Bài 4",
                     f"cặp {dao}: điểm L (lẻ) không nằm bên trái ảnh so với R (chẵn)")

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
HO_PHO_BIEN = ("nguyen", "tran", "le", "pham", "hoang", "huynh", "phan", "vu", "vo", "dang",
               "bui", "do", "ho", "ngo", "duong", "ly")
RE_TEN = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")
RE_TEN_THUONG = re.compile(r"(?:^|[^a-z])(" + "|".join(HO_PHO_BIEN) + r")[._-][a-z]+[._-][a-z]+", re.I)
RE_TOA_DO = re.compile(r"-?\d{1,3}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}")
RE_BIEN_SO = re.compile(r"\b\d{2}[A-Z]{1,2}-?\s?\d{3}\.?\d{2}\b")

def tuychon_danh_tinh_nang_cao(L):
    """(+) Thay hoso_danh_tinh_co_ban: tên thật (Ho_Ten, ho.ten.dem chữ thường), toạ độ có hoặc không
    có chữ GPS, biển số kiểu 30A-512.34. KHÔNG cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí.
    vi_tri là đúng cột chứa thông tin lộ danh tính (file hoặc ghi_chu)."""
    for r in L["manifest"]:
        f, gc = r["file"], r["ghi_chu"]
        if RE_TEN.search(f):
            flag("hoso", f, "file", "danh_tinh_ten", "cao", "Ô 2", "tên thật dạng Ho_Ten trong tên file")
        elif RE_TEN_THUONG.search(f):
            flag("hoso", f, "file", "danh_tinh_ten_nang_cao", "cao", "Ô 2", "tên thật dạng ho.ten (chữ thường) trong tên file")
        if RE_TEN.search(gc) or RE_TEN_THUONG.search(gc):
            flag("hoso", f, "ghi_chu", "danh_tinh_ten", "cao", "Ô 2", "tên thật trong ghi chú")
        if RE_TOA_DO.search(gc):
            if re.search(r"gps", gc, re.I):
                flag("hoso", f, "ghi_chu", "danh_tinh_gps", "cao", "Ô 2", f"toạ độ GPS trong ghi chú: '{gc}'")
            else:
                flag("hoso", f, "ghi_chu", "danh_tinh_gps_nang_cao", "cao", "Ô 2", f"toạ độ không ghi chữ GPS: '{gc}'")
        if RE_BIEN_SO.search(gc) or RE_BIEN_SO.search(f):
            flag("hoso", f, "ghi_chu" if RE_BIEN_SO.search(gc) else "file", "danh_tinh_bien_so", "cao", "Ô 2",
                 "biển số xe lộ danh tính")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống).
    "MAR cao" = MAR >= 0,5 (ngưỡng tuyệt đối trên môi trong: miệng mở cao bằng nửa bề ngang).
    Chỉ đếm sự kiện đủ số frame tối thiểu (sự kiện gõ đảo end<start vẫn đếm) khi so với kịch bản."""
    kb_clip = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip, rows in L["frames"].items():
        mars = [mar(diem_dung_duoc(L, clip, int(r["frame"]))) for r in rows]
        cao = [m is not None and m >= 0.5 and r["mouth"] not in ("yawn", "occluded") for m, r in zip(mars, rows)]
        for a, b in runs(cao):
            if b - a + 1 >= 10:
                nhan = Counter(rows[i]["mouth"] for i in range(a, b + 1)).most_common()
                flag("dms", clip, f"{a}-{b}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR >= 0,5 liên tục {b-a+1} frame nhưng mouth={nhan} — ngáp bỏ sót?")
        kb = L["kich_ban"].get(kb_clip.get(clip, ""))
        if not kb:
            continue
        ky_vong = Counter()
        for muc in kb["su_kien_ky_vong"].split(";"):
            if "=" in muc:
                k, v = muc.split("="); ky_vong[k.strip()] = int(v)
        thuc = Counter(e["event"] for e in L["events"].get(clip, [])
                       if abs(int(e["end"]) - int(e["start"])) + 1 >= SO_FRAME_TOI_THIEU.get(e["event"], 1))
        if +ky_vong != +thuc:
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS",
                 f"kịch bản {kb['scenario']} kỳ vọng {dict(ky_vong) or '-'}, đã gán {dict(thuc) or '-'}")

def _trong_hop(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]

def _do_tuong_phan_ghe(L, img, cs):
    """Độ lệch chuẩn độ sáng ở 1/3 trên của box child_seat. Ghế trống là mặt đệm phẳng (~12–22);
    có trẻ thì thấy đầu/vai nên tương phản cao hơn (~27–33 trên lô luyện). Không đọc được ảnh -> None."""
    try:
        import numpy as np
        from PIL import Image
        info = next(i for i in L["coco"]["images"] if i["id"] == img)
        im = np.asarray(Image.open(os.path.join(L["thu_muc"], "oms", "anh", info["file_name"])).convert("L"), dtype=float)
        x, y, w, h = (int(v) for v in cs["bbox"])
        vung = im[y + 5:y + h // 3, x + 10:x + w - 10]
        return float(vung.std()) if vung.size else None
    except (OSError, StopIteration, ImportError):
        return None

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ'. Ghế trẻ em trống là hợp lệ, nên chỉ
    cờ khi phần trên ghế có tương phản cao (có vật thể); vẫn phải mở ảnh để quyết."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        seats = [a for a in anns if ten[a["category_id"]] == "child_seat"]
        for p in persons:
            at, pose = p.get("attributes", {}), L["pose"].get(p["id"], {})
            h = [pose.get(k) for k in (12, 13)]
            if all(q is not None and q["x"] != "" and q["outside"] == "0" for q in h):
                hx = (float(h[0]["x"]) + float(h[1]["x"])) / 2
                hy = (float(h[0]["y"]) + float(h[1]["y"])) / 2
                vung = [s for s, b in L["vung_ghe"].items() if _trong_hop(hx, hy, b)]
                if vung and at.get("seat") not in vung:
                    flag("oms", img, f"ann={p['id']}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"seat={at.get('seat')} nhưng trung điểm hông ({hx:.0f},{hy:.0f}) ở {vung[0]}")
            if at.get("belt") == "fastened" and pose and not any(_visible(pose.get(k)) for k in (6, 7)):
                flag("oms", img, f"ann={p['id']}", "belt_khong_can_cu", "tb", "Bài 1",
                     "belt=fastened nhưng hai vai không Visible — có thấy dây không? (không thấy -> unknown)")
        for cs in seats:
            x, y, w, h = cs["bbox"]
            s_ghe = cs.get("attributes", {}).get("seat")
            co_tre = False
            for p in persons:
                px, py, pw, ph = p["bbox"]
                cx, cy = px + pw / 2, py + ph / 2
                if x <= cx <= x + w and y <= cy <= y + h:
                    if p.get("attributes", {}).get("seat") != s_ghe:
                        flag("oms", img, f"ann={p['id']}", "ghe_tre_lech", "tb", "Bài 1",
                             f"person nằm trong child_seat {s_ghe} nhưng seat={p['attributes'].get('seat')}")
                    co_tre = co_tre or p.get("attributes", {}).get("age") == "child"
            if not co_tre and not any(p.get("attributes", {}).get("seat") == s_ghe
                                      and p.get("attributes", {}).get("age") == "child" for p in persons):
                do_lech = _do_tuong_phan_ghe(L, img, cs)
                if do_lech is None or do_lech > 25:
                    flag("oms", img, f"ann={cs['id']}", "ghe_tre_khong_tre", "tb", "Bài 1",
                         f"child_seat {s_ghe} không có person child nhưng phần trên ghế có vật thể "
                         f"(độ lệch chuẩn sáng {do_lech if do_lech is None else round(do_lech, 1)} > 25) — thiếu nhãn trẻ? mở ảnh")

def _dao(d):
    """frame có skeleton trái/phải đảo (đã báo dao_trai_phai) -> không tính nhảy điểm."""
    def tb(ids):
        xs = [d[i][0] for i in ids if i in d]
        return statistics.mean(xs) if xs else None
    for tr, ph in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
        a, b = tb(SKELETON[tr]), tb(SKELETON[ph])
        if a is not None and b is not None and a >= b:
            return True
    return False

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame.
    Thứ tự dọc mắt < mũi < miệng KHÔNG xuất cờ: lô có kịch bản ngẩng đầu (camera táp-lô) nên
    mắt thấp hơn mũi là hợp lệ — quy tắc này chỉ sinh câu hỏi, để người kiểm xem video DMS-06."""
    for clip, rows in L["frames"].items():
        truoc, nhay = None, defaultdict(list)
        for r in rows:
            fr = int(r["frame"])
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            rong = x2 - x1
            d = diem_dung_duoc(L, clip, fr)
            ngoai = sorted(i for i, (x, y) in d.items() if not (x1 <= x <= x2 and y1 <= y <= y2))
            if ngoai:
                flag("dms", clip, f"{fr}", "diem_ngoai_hop", "tb", "Bài 3", f"điểm {ngoai} nằm ngoài hộp mặt")
            if truoc is not None:
                for sk, ids in SKELETON.items():
                    dc = [math.hypot(d[i][0] - truoc[i][0], d[i][1] - truoc[i][1]) for i in ids if i in d and i in truoc]
                    if dc and statistics.median(dc) > 0.10 * rong and not (_dao(d) or _dao(truoc)):
                        nhay[sk].append(fr)
            truoc = d
        for sk, frs in nhay.items():
            for a, b in gop_frame(frs, gap=3):
                flag("dms", clip, f"{a}-{b}", "nhay_diem", "tb", "Bài 3",
                     f"{sk}: cả skeleton dịch > 10% bề rộng mặt giữa hai frame liền nhau")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    # hoso_thieu_phieu_co_ban -> thay bằng todo1_hoso_phieu (synthetic không cần phiếu).
    # hoso_danh_tinh_co_ban   -> thay bằng tuychon_danh_tinh_nang_cao (không cờ 'GPS tắt', báo đúng cột).
    for fn in (dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
