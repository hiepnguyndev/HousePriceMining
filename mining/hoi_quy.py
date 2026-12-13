"""Bước 2 - Hồi quy dự đoán giá bán (tỷ VNĐ)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from common import CAT, NUM, OUT, SEED, load_warehouse, preprocessor

df = load_warehouse()
X, y = df[NUM + CAT], df["GiaTy"]
# stratify theo phân khúc để train/test giống bước phân lớp
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=df["TenPhanKhuc"], random_state=SEED)

models = {
    "Baseline (mean)": DummyRegressor(),
    "Ridge (log y)": TransformedTargetRegressor(make_pipeline(preprocessor(), Ridge(1.0)),
                                                func=np.log, inverse_func=np.exp),
    "Random Forest": make_pipeline(preprocessor(False),
                                   RandomForestRegressor(300, min_samples_leaf=3, n_jobs=-1, random_state=SEED)),
    "Gradient Boosting": make_pipeline(preprocessor(False),
                                       HistGradientBoostingRegressor(max_iter=500, learning_rate=0.05, random_state=SEED)),
}
rows, preds = [], {}
for name, m in models.items():
    p = m.fit(X_tr, y_tr).predict(X_te)
    preds[name] = p
    rows.append({"Model": name, "MAE (tỷ)": mean_absolute_error(y_te, p),
                 "RMSE (tỷ)": root_mean_squared_error(y_te, p), "R2": r2_score(y_te, p)})
    print(f"{name:20s} MAE={rows[-1]['MAE (tỷ)']:.3f}  RMSE={rows[-1]['RMSE (tỷ)']:.3f}  R2={rows[-1]['R2']:.3f}")
res = pd.DataFrame(rows).round(4)
res.to_csv(OUT / "hoi_quy_so_sanh.csv", index=False, encoding="utf-8-sig")

best = res.loc[res["R2"].idxmax(), "Model"]
plt.figure(figsize=(5.5, 5.5))
plt.scatter(y_te, preds[best], s=4, alpha=0.3)
plt.plot([1, 11.5], [1, 11.5], "r--")
plt.xlabel("Giá thực (tỷ)"); plt.ylabel("Giá dự đoán (tỷ)"); plt.title(f"Thực tế vs dự đoán - {best}")
plt.tight_layout(); plt.savefig(OUT / "hoi_quy_thuc_vs_du_doan.png", dpi=120); plt.close()
