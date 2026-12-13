"""Dùng chung cho các bước khai phá: đọc kho (star schema), tạo đặc trưng, tiền xử lý."""
from pathlib import Path
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
WH = ROOT / "data" / "warehouse"
OUT = Path(__file__).resolve().parent / "output"
OUT.mkdir(exist_ok=True)
SEED = 42
TY = 1_000_000_000

NUM = ["DienTich", "MatTien", "DuongVao", "SoTang", "SoPhongNgu", "SoPhongTam"]
CAT = ["TinhThanh", "QuanHuyen", "TinhTrangPhapLy", "TinhTrangNoiThat", "HuongNha", "HuongBanCong"]
# GiaBan, GiaMoiM2 suy ra trực tiếp nhãn -> KHÔNG đưa vào đặc trưng (tránh data leakage)


def load_warehouse():
    """Join Fact_TinBan với các bảng Dim -> 1 bảng phẳng để khai phá."""
    rd = lambda n: pd.read_csv(WH / f"{n}.csv", encoding="utf-8-sig")
    huong = rd("Dim_Huong").set_index("MaHuong")["TenHuong"]
    df = (rd("Fact_TinBan")
          .merge(rd("Dim_ViTri"), on="MaViTri")
          .merge(rd("Dim_PhapLy"), on="MaPhapLy")
          .merge(rd("Dim_NoiThat"), on="MaNoiThat")
          .merge(rd("Dim_PhanKhucGia")[["MaPhanKhuc", "TenPhanKhuc"]], on="MaPhanKhuc"))
    df["HuongNha"] = df["MaHuongNha"].map(huong)
    df["HuongBanCong"] = df["MaHuongBanCong"].map(huong)
    df["GiaTy"] = df["GiaBan"] / TY
    return df.sort_values("MaTin").reset_index(drop=True)


def preprocessor(scale=True):
    """Điền thiếu + mã hoá. Đặt trong Pipeline nên chỉ fit trên tập train.
    - Số: median (+ cờ thiếu, vì 'không ghi mặt tiền' cũng là thông tin), chuẩn hoá z-score.
    - Phân loại: one-hot, gộp giá trị hiếm (<30 tin) thành 1 nhóm để giảm số chiều QuanHuyen."""
    num_steps = [SimpleImputer(strategy="median", add_indicator=True)]
    if scale:
        num_steps.append(StandardScaler())
    return ColumnTransformer([
        ("num", make_pipeline(*num_steps), NUM),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30,
                              sparse_output=False), CAT),
    ])
