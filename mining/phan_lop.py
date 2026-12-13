"""Bước 1 - Phân lớp phân khúc giá (Thap / Trung Binh / Kha / Cao) từ đặc điểm nhà."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report, f1_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier, export_text
from common import CAT, NUM, OUT, SEED, load_warehouse, preprocessor

LABELS = ["Thap", "Trung Binh", "Kha", "Cao"]
df = load_warehouse()
X, y = df[NUM + CAT], df["TenPhanKhuc"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
print(f"Train {len(X_tr)} | Test {len(X_te)}")

models = {
    "Naive Bayes": make_pipeline(preprocessor(), GaussianNB()),
    "Logistic Regression": make_pipeline(preprocessor(), LogisticRegression(max_iter=2000)),
    "KNN (k=15)": make_pipeline(preprocessor(), KNeighborsClassifier(15)),
    "Decision Tree": make_pipeline(preprocessor(False),
                                   DecisionTreeClassifier(max_depth=10, min_samples_leaf=20, random_state=SEED)),
    "Random Forest": make_pipeline(preprocessor(False),
                                   RandomForestClassifier(300, min_samples_leaf=3, n_jobs=-1, random_state=SEED)),
}
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
rows = []
for name, m in models.items():
    cv_f1 = cross_val_score(m, X_tr, y_tr, cv=cv, scoring="f1_macro", n_jobs=-1)
    m.fit(X_tr, y_tr)
    p = m.predict(X_te)
    rows.append({"Model": name, "CV F1-macro": cv_f1.mean(), "Test Accuracy": accuracy_score(y_te, p),
                 "Test F1-macro": f1_score(y_te, p, average="macro")})
    print(f"{name:20s} CV-F1={cv_f1.mean():.3f}±{cv_f1.std():.3f}  test acc={rows[-1]['Test Accuracy']:.3f}")
res = pd.DataFrame(rows).sort_values("Test F1-macro", ascending=False).round(4)
res.to_csv(OUT / "phan_lop_so_sanh.csv", index=False, encoding="utf-8-sig")

best_name = res.iloc[0]["Model"]
best = models[best_name]
p = best.predict(X_te)
report = classification_report(y_te, p, labels=LABELS)
print(f"\nMô hình tốt nhất: {best_name}\n{report}")
(OUT / "phan_lop_report.txt").write_text(f"{res.to_string(index=False)}\n\nBest: {best_name}\n{report}", encoding="utf-8")
ConfusionMatrixDisplay.from_predictions(y_te, p, labels=LABELS, cmap="Blues")
plt.title(f"Confusion matrix - {best_name}"); plt.tight_layout(); plt.savefig(OUT / "phan_lop_confusion.png", dpi=120); plt.close()

# Tầm quan trọng đặc trưng (Random Forest) + luật từ cây quyết định nông (dễ giải thích trong báo cáo)
rf = models["Random Forest"]
names = rf[0].get_feature_names_out()
imp = pd.Series(rf[-1].feature_importances_, index=names).sort_values(ascending=False).head(15)
imp[::-1].plot.barh(figsize=(7, 5), title="Top 15 đặc trưng quan trọng (Random Forest)")
plt.tight_layout(); plt.savefig(OUT / "phan_lop_feature_importance.png", dpi=120); plt.close()

shallow = make_pipeline(preprocessor(False), DecisionTreeClassifier(max_depth=3, random_state=SEED)).fit(X_tr, y_tr)
rules = export_text(shallow[-1], feature_names=list(shallow[0].get_feature_names_out()))
(OUT / "phan_lop_cay_depth3.txt").write_text(rules, encoding="utf-8")
json.dump({"best": best_name, "top_features": imp.round(4).to_dict()},
          open(OUT / "phan_lop_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
