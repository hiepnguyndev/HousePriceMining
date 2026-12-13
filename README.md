# HousePriceMining

Kho dữ liệu nhà đất và khai phá giá nhà Việt Nam. Dữ liệu đi qua các bước sau:

```
CSV Kaggle (30.229 tin)
  → ETL (etl/etl.py)                  làm sạch, chuẩn hoá, tách chiều
  → Kho star schema (SQL Server)      database KhoNhaDat, 29.610 tin
  → Cube OLAP (SSAS)                  cube KhoNhaDat
  → Khai phá dữ liệu (mining/)        phân lớp, hồi quy, phân cụm, luật kết hợp
  → Hệ thống web                      FastAPI (backend/) + React (frontend/)
```


## Mục lục
1. [Cấu trúc thư mục](#1-cấu-trúc-thư-mục)
2. [Cài đặt](#2-cài-đặt)
3. [Chạy từng bước](#3-chạy-từng-bước)
4. [ETL](#4-etl)
5. [Kho dữ liệu và cube OLAP](#5-kho-dữ-liệu-và-cube-olap)
6. [Khai phá dữ liệu](#6-khai-phá-dữ-liệu)
7. [Hệ thống web](#7-hệ-thống-web)
8. [Lỗi thường gặp](#8-lỗi-thường-gặp)

## 1. Cấu trúc thư mục
```
HousePriceMining/
├── data/
│   ├── vietnam_housing_dataset.csv   dữ liệu gốc (Kaggle)
│   └── warehouse/                    kho dạng CSV: Fact_TinBan + 5 bảng Dim_* (do ETL sinh ra)
├── etl/etl.py                        ETL: CSV gốc → data/warehouse/*.csv + sql/load_data.sql
├── sql/
│   ├── create_warehouse.sql          tạo database KhoNhaDat và 6 bảng (khoá chính, khoá ngoại)
│   └── load_data.sql                 lệnh INSERT dữ liệu (do ETL sinh ra)
├── KhoNhaDat_OLAP/                   project SSAS: data source, data source view, 5 chiều, cube KhoNhaDat
├── mining/
│   ├── common.py                     đọc kho, join Fact + Dim, Pipeline tiền xử lý dùng chung
│   ├── phan_lop.py                   phân lớp phân khúc giá
│   ├── hoi_quy.py                    hồi quy giá
│   ├── phan_cum.py                   phân cụm K-Means
│   ├── luat_ket_hop.py               luật kết hợp Apriori
│   ├── run_all.py                    chạy lần lượt 4 file trên
│   ├── train_models.py               train model cuối trên toàn bộ kho cho hệ thống web
│   ├── output/                       bảng kết quả (CSV, TXT, JSON) và biểu đồ (PNG)
│   └── models/                       model đã train (.joblib) + meta.json (danh mục cho form)
├── backend/main.py                   API FastAPI, phục vụ luôn bản build của frontend
├── frontend/                         giao diện React + Vite; src/ là mã nguồn, dist/ là bản build
├── docs/screenshots/                 ảnh chụp 5 trang giao diện
└── requirements.txt
```

## 2. Cài đặt
Yêu cầu:
- Python 3 (dự án chạy trên Python 3.13) và các thư viện trong `requirements.txt`.
- SQL Server + SSMS: chỉ cần cho bước tạo kho.
- Visual Studio có extension Analysis Services: chỉ cần cho cube OLAP.
- Node.js 18+: chỉ cần khi sửa giao diện React.

```
pip install -r requirements.txt
```

`scikit-learn` được ghim ở bản 1.10.0 vì các file `.joblib` trong `mining/models/` được train bằng bản này.
Nếu cài bản khác thì chạy lại `python mining/train_models.py`.

Dữ liệu: tải [Vietnam Housing Dataset 2024](https://www.kaggle.com/datasets/nguyentiennhan/vietnam-housing-dataset-2024)
trên Kaggle, giải nén, đặt file CSV vào `data/vietnam_housing_dataset.csv`.

## 3. Chạy từng bước
Chạy các lệnh ở thư mục gốc `HousePriceMining`.

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1. ETL | `python etl/etl.py` | `data/warehouse/*.csv`, `sql/load_data.sql` |
| 2. Kho | Trong SSMS chạy `sql/create_warehouse.sql`, sau đó `sql/load_data.sql` | database `KhoNhaDat` |
| 3. OLAP | Mở `KhoNhaDat_OLAP/KhoNhaDat_OLAP.slnx` bằng Visual Studio, sửa connection trong `KhoNhaDat.ds` nếu cần, rồi Deploy | cube `KhoNhaDat` trên Analysis Services |
| 4. Khai phá | `python mining/run_all.py` | `mining/output/` |
| 5. Train model | `python mining/train_models.py` | `mining/models/` |
| 6. Hệ thống | `python -m uvicorn backend.main:app --port 8000` | mở http://localhost:8000 |

`etl.py` nhận đường dẫn CSV khác qua tham số: `python etl/etl.py duong_dan.csv`.

Bước 4–6 chỉ đọc `data/warehouse/*.csv`, không cần SQL Server hay SSAS. Repo đã có sẵn `data/warehouse/`,
`mining/output/`, `mining/models/` và `frontend/dist/`, nên muốn demo nhanh thì chạy thẳng bước 6.

## 4. ETL
File `etl/etl.py` làm các việc sau, theo thứ tự:

1. **Làm sạch:** bỏ dòng trùng, ép kiểu số, bỏ dòng có giá hoặc diện tích ≤ 0 và dòng thiếu địa chỉ.
2. **Lọc nhiễu:** bỏ dòng có diện tích nằm ngoài khoảng `[Q1 − 3·IQR, Q3 + 3·IQR]`.
3. **Tách địa chỉ** `"..., Quận/Huyện, Tỉnh/Thành"` thành `TinhThanh`, `QuanHuyen`. Các cách viết khác nhau
   của cùng một tỉnh (`TP. HCM`, `Tphcm`, `HN`, lỗi gõ `Hồ Chí Mính`...) được gộp lại; tên không thuộc
   63 tỉnh thành thì ghi `Khong Ro`.
4. **Chuẩn hoá text:** bỏ dấu tiếng Việt, viết hoa chữ cái đầu mỗi từ (`Ho Chi Minh`, `Dong - Nam`).
   Giá trị tiếng Anh được dịch (`Have certificate` → `Co So Do So Hong`, `Sale contract` → `Hop Dong Mua Ban`,
   `Full` → `Day Du`, `Basic` → `Co Ban`). Text bị thiếu ghi `Khong Ro`.
5. **Tiền tệ:** đổi giá từ tỷ sang VNĐ. Tính thêm `GiaMoiM2 = GiaBan / DienTich` (VNĐ/m²).
6. **Phân khúc giá:** Thấp (< 4 tỷ), Trung bình (4–6 tỷ), Khá (6–8 tỷ), Cao (≥ 8 tỷ).
7. **Ghi kết quả:** 6 file CSV trong `data/warehouse/` và `sql/load_data.sql` (INSERT theo lô 1.000 dòng).

Giá trị số bị thiếu (mặt tiền, số tầng...) được giữ NULL trong kho. Việc điền thiếu làm ở bước khai phá và
chỉ tính trên tập train.

## 5. Kho dữ liệu và cube OLAP
**Star schema** (database `KhoNhaDat`):

| Bảng | Cột chính | Số dòng |
|---|---|---|
| `Fact_TinBan` | MaTin, 6 khoá ngoại; DienTich, MatTien, DuongVao, SoTang, SoPhongNgu, SoPhongTam, GiaBan, GiaMoiM2 | 29.610 |
| `Dim_ViTri` | MaViTri, TinhThanh, QuanHuyen | 309 |
| `Dim_PhapLy` | MaPhapLy, TinhTrangPhapLy | 3 |
| `Dim_NoiThat` | MaNoiThat, TinhTrangNoiThat | 3 |
| `Dim_Huong` | MaHuong, TenHuong | 9 |
| `Dim_PhanKhucGia` | MaPhanKhuc, TenPhanKhuc, GiaTu, GiaDen (VNĐ) | 4 |

`Dim_Huong` là chiều đóng nhiều vai trò: Fact có hai khoá `MaHuongNha` và `MaHuongBanCong` cùng trỏ vào nó.

**Cube `KhoNhaDat`** (project `KhoNhaDat_OLAP/`):
- Measure: `So Tin`, `Tong Dien Tich`, `Tong Gia Ban`, `Tong Gia Moi M2`.
- Chiều: `Dim Vi Tri`, `Dim Phap Ly`, `Dim Noi That`, `Dim Phan Khuc Gia`, và `Dim Huong` dùng hai lần
  thành `Huong Nha`, `Huong Ban Cong`.

## 6. Khai phá dữ liệu
Đầu vào là bảng phẳng sau khi join Fact với các Dim (`common.load_warehouse`, 29.610 tin).

- Đặc trưng: 6 thuộc tính số (DienTich, MatTien, DuongVao, SoTang, SoPhongNgu, SoPhongTam) và 6 thuộc tính
  phân loại (TinhThanh, QuanHuyen, pháp lý, nội thất, hướng nhà, hướng ban công).
- `GiaBan` và `GiaMoiM2` không được dùng làm đặc trưng khi dự đoán, để tránh rò rỉ nhãn (data leakage).
- Chia train/test 80/20, phân tầng theo phân khúc, `random_state=42`.
- Tiền xử lý đặt trong Pipeline nên chỉ fit trên tập train: số thì điền median và thêm cờ thiếu, rồi chuẩn hoá
  z-score; phân loại thì one-hot, gộp giá trị xuất hiện dưới 30 lần vào một nhóm.

| Bài toán | File | Thuật toán | Kết quả trên tập test |
|---|---|---|---|
| Phân lớp phân khúc giá | `phan_lop.py` | Naive Bayes, Logistic Regression, KNN (k=15), Decision Tree, **Random Forest**; chọn model bằng CV 5-fold F1-macro | RF: accuracy 0,598, F1-macro 0,601 |
| Hồi quy giá (tỷ VNĐ) | `hoi_quy.py` | Ridge (trên log giá), Random Forest, **Gradient Boosting** | GBM: R² 0,65, MAE 0,99 tỷ (baseline dự đoán trung bình: MAE 1,83 tỷ) |
| Phân cụm | `phan_cum.py` | K-Means trên DienTich, triệu/m², SoTang, SoPhongNgu (log1p + chuẩn hoá); chọn k bằng Elbow + Silhouette, k = 4 | 4 nhóm, xem bảng dưới |
| Luật kết hợp | `luat_ket_hop.py` | Apriori, support ≥ 0,03, confidence ≥ 0,5, lift > 1,2, vế phải là một phân khúc | `DienTich=Nho & SoTang=1-2 → Thap` (conf 0,65, lift 2,87) |

Bốn cụm (trung vị, theo `mining/output/phan_cum_profile.csv`):

| Cụm | Số tin | Diện tích | Đơn giá | Số tầng | Giá | Tỷ lệ ở HN/HCM | Mô tả |
|---|---|---|---|---|---|---|---|
| 0 | 5.345 | 100 m² | 42 tr/m² | 2 | 4,1 tỷ | 28% | nhà rộng, đơn giá thấp, phần lớn ở tỉnh |
| 1 | 10.623 | 40 m² | 158 tr/m² | 5 | 6,3 tỷ | 98% | nhà phố nhỏ, nhiều tầng, nội thành đắt |
| 2 | 4.849 | 48 m² | 94 tr/m² | 2 | 4,45 tỷ | 87% | nhà nhỏ, thấp tầng ở thành phố |
| 3 | 8.793 | 70 m² | 92 tr/m² | 3 | 6,8 tỷ | 68% | nhà trung bình–rộng, tổng giá cao nhất |

Luật kết hợp dùng các item: 5 tỉnh nhiều tin nhất (còn lại gộp `Tinh Khac`), diện tích chia 3 mức theo
phân vị (Nho/Vua/Lon), số tầng (1-2, 3-4, 5+), pháp lý, nội thất, có ghi mặt tiền hay không, phân khúc.

**Kết quả trong `mining/output/`:**
- Phân lớp: `phan_lop_so_sanh.csv`, `phan_lop_report.txt`, `phan_lop_confusion.png`,
  `phan_lop_feature_importance.png`, `phan_lop_summary.json`, cây quyết định độ sâu 3 `phan_lop_cay_depth3.txt`.
- Hồi quy: `hoi_quy_so_sanh.csv`, `hoi_quy_thuc_vs_du_doan.png`.
- Phân cụm: `phan_cum_chon_k.png`, `phan_cum_scatter.png`, `phan_cum_profile.csv`, `phan_cum_nhan.csv` (cụm của từng tin).
- Luật kết hợp: `luat_ket_hop.csv`.

**Model cho hệ thống** (`train_models.py`): train lại trên toàn bộ kho, gồm Random Forest (phân khúc),
Gradient Boosting (giá) và K-Means k = 4, lưu vào `mining/models/` cùng `meta.json`.

## 7. Hệ thống web
**Backend** (`backend/main.py`, FastAPI) load kho và 3 model một lần khi khởi động. Nếu chưa có
`mining/models/meta.json` thì server dừng và báo cần chạy `train_models.py`. Swagger ở http://localhost:8000/docs.

| API | Chức năng |
|---|---|
| `GET /api/meta` | danh mục tỉnh/quận, pháp lý, nội thất, hướng cho form dự đoán |
| `GET /api/overview?tinh=...` | KPI, số tin theo phân khúc, top 15 đơn giá, bảng chéo tỉnh × phân khúc; lọc được theo một hoặc nhiều tỉnh |
| `POST /api/predict` | giá (GBM), phân khúc và xác suất (RF), cụm (K-Means), giá tham khảo cùng quận; ô số để trống thì model tự điền median |
| `GET /api/clusters` | profile 4 cụm |
| `GET /api/rules?min_conf=0.5` | luật kết hợp, lọc theo confidence |
| `GET /api/evaluation` | bảng so sánh model phân lớp và hồi quy |
| `/api/images/<tên>.png` | biểu đồ trong `mining/output/` |

Khi có `frontend/dist/`, backend phục vụ luôn giao diện ở `/`, nên demo chỉ cần một lệnh.

**Frontend** (`frontend/`, React 19 + Vite + Recharts) có 5 trang, mã nguồn ở `frontend/src/pages/`:

| Trang | File | Ảnh |
|---|---|---|
| Tổng quan kho | `Overview.jsx` | `docs/screenshots/1_overview.png` |
| Dự đoán giá | `Predict.jsx` | `docs/screenshots/2_predict.png` |
| Phân cụm | `Clusters.jsx` | `docs/screenshots/3_clusters.png` |
| Luật kết hợp | `Rules.jsx` | `docs/screenshots/4_rules.png` |
| Đánh giá model | `Evaluation.jsx` | `docs/screenshots/5_eval.png` |

Sửa giao diện (mở 2 terminal):
```
python -m uvicorn backend.main:app --reload --port 8000

cd frontend
npm install
npm run dev          # mở http://localhost:5173, /api được proxy sang cổng 8000
```
Sửa xong chạy `npm run build` để cập nhật `frontend/dist/`, là bản backend phục vụ ở cổng 8000.

## 8. Lỗi thường gặp
| Lỗi | Cách sửa |
|---|---|
| `uvicorn : The term 'uvicorn' is not recognized` | Dùng `python -m uvicorn ...` (thư mục Scripts của Python chưa có trong PATH) |
| Lỗi version scikit-learn hoặc lỗi unpickle khi load model | Chạy `python mining/train_models.py` để train lại trên máy |
| `Chưa có model. Chạy: python mining/train_models.py` | Chạy đúng lệnh đó |
| `Thiếu <file>.csv. Chạy python mining/run_all.py` (lỗi 404 ở trang Phân cụm, Luật, Đánh giá) | Chạy `python mining/run_all.py` |
| `Thiếu cột [...]` khi chạy ETL | File CSV không đúng bộ Kaggle ở mục 2; kiểm tra lại tên cột |
| Trang web trắng ở cổng 8000 | Kiểm tra có `frontend/dist/`; nếu không có thì `cd frontend && npm install && npm run build` |
