"""Bước 3 - Phân cụm K-Means các tin bán theo diện tích, quy mô, đơn giá/m2."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from common import OUT, SEED, load_warehouse

df = load_warehouse()
df["TrieuMoiM2"] = df["GiaMoiM2"] / 1e6
FEATS = ["DienTich", "TrieuMoiM2", "SoTang", "SoPhongNgu"]
# log1p giảm lệch phải, rồi chuẩn hoá để các thuộc tính cùng thang đo
prep = make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p), StandardScaler())
Z = prep.fit_transform(df[FEATS])

# Chọn k: Elbow (inertia) + Silhouette (tính trên mẫu 5000 dòng cho nhanh)
ks, inertia, sil = range(2, 9), [], []
rng = np.random.default_rng(SEED).choice(len(Z), 5000, replace=False)
for k in ks:
    km = KMeans(k, n_init=10, random_state=SEED).fit(Z)
    inertia.append(km.inertia_)
    sil.append(silhouette_score(Z[rng], km.labels_[rng]))
    print(f"k={k} inertia={km.inertia_:.0f} silhouette={sil[-1]:.3f}")
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].plot(ks, inertia, "o-"); ax[0].set_title("Elbow"); ax[0].set_xlabel("k")
ax[1].plot(ks, sil, "o-"); ax[1].set_title("Silhouette"); ax[1].set_xlabel("k")
plt.tight_layout(); plt.savefig(OUT / "phan_cum_chon_k.png", dpi=120); plt.close()

K = 4  # cân bằng giữa silhouette và khả năng diễn giải (xem phan_cum_chon_k.png)
df["Cum"] = KMeans(K, n_init=10, random_state=SEED).fit_predict(Z)
profile = df.groupby("Cum").agg(SoTin=("MaTin", "size"), DienTich=("DienTich", "median"),
                                TrieuMoiM2=("TrieuMoiM2", "median"), SoTang=("SoTang", "median"),
                                SoPhongNgu=("SoPhongNgu", "median"), GiaTy=("GiaTy", "median"),
                                TyLeHN_HCM=("TinhThanh", lambda s: s.isin(["Ha Noi", "Ho Chi Minh"]).mean()))
mix = pd.crosstab(df["Cum"], df["TenPhanKhuc"], normalize="index")[["Thap", "Trung Binh", "Kha", "Cao"]]
profile = profile.join(mix.add_prefix("%")).round(2)
print(profile.to_string())
profile.to_csv(OUT / "phan_cum_profile.csv", encoding="utf-8-sig")
df[["MaTin", "Cum"]].to_csv(OUT / "phan_cum_nhan.csv", index=False)

plt.figure(figsize=(7, 5))
for c in range(K):
    s = df[df["Cum"] == c]
    plt.scatter(s["DienTich"], s["TrieuMoiM2"], s=3, alpha=0.4, label=f"Cụm {c}")
plt.yscale("log"); plt.xlabel("Diện tích (m2)"); plt.ylabel("Đơn giá (triệu/m2, log)")
plt.legend(markerscale=4); plt.title("K-Means: diện tích vs đơn giá"); plt.tight_layout()
plt.savefig(OUT / "phan_cum_scatter.png", dpi=120); plt.close()
