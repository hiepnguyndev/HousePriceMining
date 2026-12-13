"""ETL: CSV Kaggle -> bảng chiều, bảng sự kiện (CSV) và sql/load_data.sql."""
import re
import sys
import unicodedata
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "vietnam_housing_dataset.csv"
OUT = ROOT / "data" / "warehouse"
UNKNOWN = "Khong Ro"
TY = 1_000_000_000  # 1 tỷ VNĐ
# Giá trị tiếng Anh trong dữ liệu gốc -> tiếng Việt
TRANSLATE = {"Have certificate": "Co So Do So Hong", "Sale contract": "Hop Dong Mua Ban",
             "Full": "Day Du", "Basic": "Co Ban"}
TINH_ALIAS = {"Tp Hcm": "Ho Chi Minh", "Tphcm": "Ho Chi Minh", "Hcm": "Ho Chi Minh",
              "Tp Ho Chi Minh": "Ho Chi Minh", "Hn": "Ha Noi", "Tp Ha Noi": "Ha Noi"}
TINH_HOP_LE = set("""An Giang|Ba Ria Vung Tau|Bac Giang|Bac Kan|Bac Lieu|Bac Ninh|Ben Tre|Binh Dinh|
Binh Duong|Binh Phuoc|Binh Thuan|Ca Mau|Can Tho|Cao Bang|Da Nang|Dak Lak|Dak Nong|Dien Bien|Dong Nai|
Dong Thap|Gia Lai|Ha Giang|Ha Nam|Ha Noi|Ha Tinh|Hai Duong|Hai Phong|Hau Giang|Hoa Binh|Hung Yen|
Khanh Hoa|Kien Giang|Kon Tum|Lai Chau|Lam Dong|Lang Son|Lao Cai|Long An|Nam Dinh|Nghe An|Ninh Binh|
Ninh Thuan|Phu Tho|Phu Yen|Quang Binh|Quang Nam|Quang Ngai|Quang Ninh|Quang Tri|Soc Trang|Son La|
Tay Ninh|Thai Binh|Thai Nguyen|Thanh Hoa|Thua Thien Hue|Tien Giang|Ho Chi Minh|Tra Vinh|Tuyen Quang|
Vinh Long|Vinh Phuc|Yen Bai""".replace("\n", "").split("|"))


def chuan_hoa(s):
    """Text -> tiếng Việt không dấu, viết hoa chữ cái đầu mỗi từ: 'đông - nam' -> 'Dong - Nam'."""
    if pd.isna(s) or not str(s).strip():
        return UNKNOWN
    s = TRANSLATE.get(str(s).strip().rstrip("."), str(s))
    s = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"\s+", " ", s).strip(" .")
    return " ".join(w[:1].upper() + w[1:].lower() for w in s.split(" ")) or UNKNOWN


def chuan_hoa_tinh(s):
    s = re.sub(r"\(.*?\)", "", str(s))           # bỏ ghi chú trong ngoặc
    s = re.split(r"\s+gi[aá]\b", s)[0]           # bỏ đuôi "giá 2tỷ380"
    s = chuan_hoa(s.replace(".", " "))
    s = TINH_ALIAS.get(s, s)
    if s.startswith("Ho Chi M"):                 # cả lỗi gõ "Hồ Chí Mính"
        s = "Ho Chi Minh"
    return s if s in TINH_HOP_LE else UNKNOWN
NUMERIC = {"Area": "DienTich", "Frontage": "MatTien", "Access Road": "DuongVao",
           "Floors": "SoTang", "Bedrooms": "SoPhongNgu", "Bathrooms": "SoPhongTam", "Price": "GiaBan"}
TEXT = ["Address", "Legal status", "Furniture state", "House direction", "Balcony direction"]

df = pd.read_csv(SRC)
missing = [c for c in [*NUMERIC, *TEXT] if c not in df.columns]
if missing:
    sys.exit(f"Thiếu cột {missing}. Các cột trong file: {list(df.columns)}")
print(f"Đọc {len(df)} dòng, {df.shape[1]} cột")
print("Tỷ lệ thiếu (%):\n", (df.isna().mean() * 100).round(1).to_string())

# 1. Trùng lặp, sai kiểu, giá trị vô lý
df = df.drop_duplicates().copy()
for c in NUMERIC:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df[(df["Area"] > 0) & (df["Price"] > 0) & df["Address"].notna()]

# 2. Nhiễu: bỏ dòng có diện tích ngoài khoảng 3*IQR
q1, q3 = df["Area"].quantile([0.25, 0.75])
df = df[df["Area"].between(q1 - 3 * (q3 - q1), q3 + 3 * (q3 - q1))].copy()

# 3. Tách địa chỉ: "..., Quận/Huyện, Tỉnh/Thành"
parts = df["Address"].astype(str).str.rstrip(" .").str.split(",")
df["TinhThanh"] = parts.apply(lambda p: chuan_hoa_tinh(p[-1]))
df["QuanHuyen"] = parts.apply(lambda p: chuan_hoa(p[-2]) if len(p) > 1 else UNKNOWN)
df.loc[df["TinhThanh"] == UNKNOWN, "QuanHuyen"] = UNKNOWN

# 3b. Chuẩn hóa text về tiếng Việt không dấu, dạng "A... B..."
for c in TEXT[1:]:
    df[c] = df[c].map(chuan_hoa)

# 3c. Tiền tệ: tỷ VNĐ -> VNĐ
df["Price"] = (df["Price"] * TY).round().astype("int64")

# 4. Chiều
def make_dim(frame, cols, key):
    d = frame[cols].drop_duplicates().sort_values(cols).reset_index(drop=True)
    d.insert(0, key, range(1, len(d) + 1))
    return d

vitri = make_dim(df, ["TinhThanh", "QuanHuyen"], "MaViTri")
phaply = make_dim(df.rename(columns={"Legal status": "TinhTrangPhapLy"}), ["TinhTrangPhapLy"], "MaPhapLy")
noithat = make_dim(df.rename(columns={"Furniture state": "TinhTrangNoiThat"}), ["TinhTrangNoiThat"], "MaNoiThat")
huong = pd.DataFrame({"TenHuong": sorted(set(df["House direction"]) | set(df["Balcony direction"]))})
huong.insert(0, "MaHuong", range(1, len(huong) + 1))
phankhuc = pd.DataFrame({"MaPhanKhuc": [1, 2, 3, 4],
                         "TenPhanKhuc": ["Thap", "Trung Binh", "Kha", "Cao"],
                         "GiaTu": [0, 4 * TY, 6 * TY, 8 * TY],
                         "GiaDen": pd.array([4 * TY, 6 * TY, 8 * TY, None], dtype="Int64")})

# 5. Sự kiện
df = df.merge(vitri, on=["TinhThanh", "QuanHuyen"], how="left")
df["MaPhapLy"] = df["Legal status"].map(dict(zip(phaply.TinhTrangPhapLy, phaply.MaPhapLy)))
df["MaNoiThat"] = df["Furniture state"].map(dict(zip(noithat.TinhTrangNoiThat, noithat.MaNoiThat)))
ma_huong = dict(zip(huong.TenHuong, huong.MaHuong))
df["MaHuongNha"] = df["House direction"].map(ma_huong)
df["MaHuongBanCong"] = df["Balcony direction"].map(ma_huong)
df["MaPhanKhuc"] = pd.cut(df["Price"], [*phankhuc.GiaTu, float("inf")], right=False,
                          labels=phankhuc.MaPhanKhuc).astype(int)
df = df.rename(columns=NUMERIC).reset_index(drop=True)
df["GiaMoiM2"] = (df["GiaBan"] / df["DienTich"]).round().astype("int64")  # VNĐ/m2
for c in ["SoTang", "SoPhongNgu", "SoPhongTam"]:
    df[c] = df[c].round().astype("Int64")
df.insert(0, "MaTin", range(1, len(df) + 1))
fact = df[["MaTin", "MaViTri", "MaPhapLy", "MaNoiThat", "MaHuongNha", "MaHuongBanCong", "MaPhanKhuc",
           "DienTich", "MatTien", "DuongVao", "SoTang", "SoPhongNgu", "SoPhongTam", "GiaBan", "GiaMoiM2"]]

# 6. Ghi CSV và script SQL
def literal(v):
    if pd.isna(v):
        return "NULL"
    if isinstance(v, str):
        return "N'" + v.replace("'", "''") + "'"
    return str(v)

tables = {"Dim_ViTri": vitri, "Dim_PhapLy": phaply, "Dim_NoiThat": noithat,
          "Dim_Huong": huong, "Dim_PhanKhucGia": phankhuc, "Fact_TinBan": fact}
OUT.mkdir(parents=True, exist_ok=True)
with open(ROOT / "sql" / "load_data.sql", "w", encoding="utf-8-sig") as f:
    f.write("USE KhoNhaDat;\nGO\nSET NOCOUNT ON;\nGO\n")
    for name, t in tables.items():
        t.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        rows = list(t.astype(object).itertuples(index=False, name=None))
        for i in range(0, len(rows), 1000):
            values = ",\n".join("(" + ",".join(map(literal, r)) + ")" for r in rows[i:i + 1000])
            f.write(f"INSERT INTO {name} ({','.join(t.columns)}) VALUES\n{values};\nGO\n")
        print(f"{name}: {len(t)} dòng")
