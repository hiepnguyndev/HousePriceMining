"""Train model cuối trên TOÀN BỘ kho và lưu ra mining/models/ để hệ thống (app) dùng.
Đánh giá model đã làm ở phan_lop.py / hoi_quy.py; ở đây chỉ fit lại với cấu hình tốt nhất."""
import json
import joblib
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from common import CAT, NUM, SEED, load_warehouse, preprocessor
from pathlib import Path

MODELS = Path(__file__).resolve().parent / "models"
MODELS.mkdir(exist_ok=True)
df = load_warehouse()
X = df[NUM + CAT]

clf = make_pipeline(preprocessor(False), RandomForestClassifier(
    200, min_samples_leaf=5, n_jobs=-1, random_state=SEED)).fit(X, df["TenPhanKhuc"])
reg = make_pipeline(preprocessor(False), HistGradientBoostingRegressor(
    max_iter=500, learning_rate=0.05, random_state=SEED)).fit(X, df["GiaTy"])

CLUSTER_FEATS = ["DienTich", "TrieuMoiM2", "SoTang", "SoPhongNgu"]
df["TrieuMoiM2"] = df["GiaMoiM2"] / 1e6
km = make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p), StandardScaler(),
                   KMeans(4, n_init=10, random_state=SEED)).fit(df[CLUSTER_FEATS])

joblib.dump(clf, MODELS / "phan_khuc_rf.joblib", compress=3)
joblib.dump(reg, MODELS / "gia_gbm.joblib", compress=3)
joblib.dump(km, MODELS / "kmeans.joblib", compress=3)
# danh mục giá trị cho form nhập liệu của app
quan = df.groupby("TinhThanh")["QuanHuyen"].apply(lambda s: sorted(s.unique())).to_dict()
meta = {"tinh_quan": quan, "cluster_feats": CLUSTER_FEATS,
        **{c: sorted(df[c].dropna().unique().tolist()) for c in CAT if c not in ("TinhThanh", "QuanHuyen")}}
json.dump(meta, open(MODELS / "meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Đã lưu model vào", MODELS)
