"""Backend FastAPI cho hệ thống khai phá giá nhà.
Chạy (từ thư mục HousePriceMining): python -m uvicorn backend.main:app --reload --port 8000
Cần chạy trước: python mining/run_all.py && python mining/train_models.py"""
import json
import sys
from pathlib import Path
from typing import Optional
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mining"))
from common import CAT, NUM, load_warehouse  # noqa: E402

MODELS, OUT = ROOT / "mining" / "models", ROOT / "mining" / "output"
LABELS = ["Thap", "Trung Binh", "Kha", "Cao"]
if not (MODELS / "meta.json").exists():
    sys.exit("Chưa có model. Chạy: python mining/train_models.py")

# Load 1 lần khi khởi động server
DF = load_warehouse()
CLF = joblib.load(MODELS / "phan_khuc_rf.joblib")
REG = joblib.load(MODELS / "gia_gbm.joblib")
KM = joblib.load(MODELS / "kmeans.joblib")
META = json.load(open(MODELS / "meta.json", encoding="utf-8"))

app = FastAPI(title="API Khai phá giá nhà Việt Nam")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"],
                   allow_headers=["*"])
app.mount("/api/images", StaticFiles(directory=OUT), name="images")   # biểu đồ PNG từ mining/output


def records(df):
    """DataFrame -> list[dict], NaN -> None để trả JSON hợp lệ."""
    return json.loads(df.to_json(orient="records", force_ascii=False))


def read_out(name):
    p = OUT / name
    if not p.exists():
        raise HTTPException(404, f"Thiếu {name}. Chạy python mining/run_all.py")
    return pd.read_csv(p, encoding="utf-8-sig")


@app.get("/api/meta")
def meta():
    """Danh mục giá trị cho form dự đoán."""
    return META


@app.get("/api/overview")
def overview(tinh: list[str] = Query(default=[])):
    """Thống kê trên kho, có lọc tỉnh (slice)."""
    d = DF[DF.TinhThanh.isin(tinh)] if tinh else DF
    if d.empty:
        raise HTTPException(404, "Không có dữ liệu cho bộ lọc này")
    by = "QuanHuyen" if len(tinh) == 1 else "TinhThanh"
    g = d.groupby(by).agg(so_tin=("MaTin", "size"), don_gia=("GiaMoiM2", "median"))
    top = (g[g.so_tin >= 30].don_gia / 1e6).nlargest(15).round(1)
    top10 = d.TinhThanh.value_counts().index[:10]
    pivot = pd.crosstab(d.loc[d.TinhThanh.isin(top10), "TinhThanh"], d.TenPhanKhuc).reindex(columns=LABELS, fill_value=0)
    return {
        "kpi": {"so_tin": len(d), "gia_trung_vi": round(d.GiaTy.median(), 2),
                "dien_tich_trung_vi": round(d.DienTich.median(), 1),
                "don_gia_trung_vi": round(d.GiaMoiM2.median() / 1e6, 1)},
        "phan_khuc": [{"ten": k, "so_tin": int(v)} for k, v in d.TenPhanKhuc.value_counts().reindex(LABELS, fill_value=0).items()],
        "top_don_gia": {"theo": by, "rows": [{"ten": k, "don_gia": v} for k, v in top.items()]},
        "pivot": records(pivot.reset_index()),
        "tinh_list": sorted(DF.TinhThanh.unique()),
    }


class House(BaseModel):
    TinhThanh: str
    QuanHuyen: str
    DienTich: float = Field(gt=0, le=1000)
    MatTien: Optional[float] = None
    DuongVao: Optional[float] = None
    SoTang: Optional[float] = None
    SoPhongNgu: Optional[float] = None
    SoPhongTam: Optional[float] = None
    TinhTrangPhapLy: str = "Khong Ro"
    TinhTrangNoiThat: str = "Khong Ro"
    HuongNha: str = "Khong Ro"
    HuongBanCong: str = "Khong Ro"


@app.post("/api/predict")
def predict(h: House):
    """Hồi quy giá + phân lớp phân khúc + gán cụm cho 1 căn nhà. Ô số để trống -> model tự điền median."""
    x = pd.DataFrame([h.model_dump()])[NUM + CAT].astype({c: float for c in NUM})
    gia = float(REG.predict(x)[0])
    proba = pd.Series(CLF.predict_proba(x)[0], index=CLF.classes_).reindex(LABELS)
    don_gia = gia * 1000 / h.DienTich   # triệu/m2
    cum = int(KM.predict(pd.DataFrame([{"DienTich": h.DienTich, "TrieuMoiM2": don_gia,
                                        "SoTang": h.SoTang, "SoPhongNgu": h.SoPhongNgu}]).astype(float))[0])
    same = DF[(DF.TinhThanh == h.TinhThanh) & (DF.QuanHuyen == h.QuanHuyen)]
    return {
        "gia_ty": round(gia, 2), "don_gia_trieu_m2": round(don_gia, 1), "cum": cum,
        "phan_khuc": proba.idxmax(), "xac_suat": {k: round(float(v), 3) for k, v in proba.items()},
        "tham_khao": None if same.empty else {
            "so_tin": len(same), "gia_trung_vi": round(same.GiaTy.median(), 2),
            "don_gia_trung_vi": round(same.GiaMoiM2.median() / 1e6, 1)},
    }


@app.get("/api/clusters")
def clusters():
    return records(read_out("phan_cum_profile.csv"))


@app.get("/api/rules")
def rules(min_conf: float = 0.5):
    r = read_out("luat_ket_hop.csv")
    return records(r[r.confidence >= min_conf])


@app.get("/api/evaluation")
def evaluation():
    return {"phan_lop": records(read_out("phan_lop_so_sanh.csv")),
            "hoi_quy": records(read_out("hoi_quy_so_sanh.csv"))}


# Sau khi `npm run build`, server phục vụ luôn frontend -> chỉ cần 1 lệnh khi demo
DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
