"""Bước 4 - Luật kết hợp (Apriori): đặc điểm nào đi kèm phân khúc giá nào."""
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from common import OUT, load_warehouse

df = load_warehouse()
top = df["TinhThanh"].value_counts().index[:5]
items = pd.DataFrame({
    "Tinh": df["TinhThanh"].where(df["TinhThanh"].isin(top), "Tinh Khac"),
    # rời rạc hoá thuộc tính số theo phân vị (quantile) -> 3 mức
    "DienTich": pd.qcut(df["DienTich"], 3, labels=["Nho", "Vua", "Lon"]),
    "SoTang": pd.cut(df["SoTang"], [0, 2, 4, 100], labels=["1-2", "3-4", "5+"]).cat.add_categories("Khong Ro").fillna("Khong Ro"),
    "PhapLy": df["TinhTrangPhapLy"],
    "NoiThat": df["TinhTrangNoiThat"],
    "CoMatTien": df["MatTien"].notna().map({True: "Co", False: "Khong Ghi"}),
    "PhanKhuc": df["TenPhanKhuc"],
}).astype(str)
basket = pd.get_dummies(items, prefix_sep="=").astype(bool)   # mỗi tin = 1 giao dịch

freq = apriori(basket, min_support=0.03, use_colnames=True)
rules = association_rules(freq, metric="confidence", min_threshold=0.5)
# chỉ giữ luật có vế phải là đúng 1 phân khúc giá và lift > 1.2 (liên hệ dương rõ rệt)
rules = rules[rules["consequents"].apply(lambda c: len(c) == 1 and next(iter(c)).startswith("PhanKhuc="))]
rules = rules[rules["lift"] > 1.2].sort_values(["lift", "confidence"], ascending=False)
fmt = lambda s: " & ".join(sorted(s))
out = pd.DataFrame({"Neu": rules["antecedents"].map(fmt), "Thi": rules["consequents"].map(fmt),
                    "support": rules["support"], "confidence": rules["confidence"],
                    "lift": rules["lift"]}).round(3)
print(f"{len(freq)} tập phổ biến, {len(out)} luật -> phân khúc\n", out.head(15).to_string(index=False))
out.to_csv(OUT / "luat_ket_hop.csv", index=False, encoding="utf-8-sig")
