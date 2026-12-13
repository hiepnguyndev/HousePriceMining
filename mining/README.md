# mining/ – Khai phá dữ liệu

Xem hướng dẫn đầy đủ của dự án ở [README.md](../README.md) (mục 6 và 7).

```
python mining/run_all.py        # chạy phan_lop, hoi_quy, phan_cum, luat_ket_hop -> output/
python mining/train_models.py   # train model cuối trên toàn bộ kho -> models/
```

| File | Nội dung | Output |
|---|---|---|
| `common.py` | đọc kho, join Fact + Dim, Pipeline điền thiếu + one-hot | |
| `phan_lop.py` | phân lớp phân khúc giá, so sánh 5 thuật toán, CV 5-fold | `phan_lop_*` |
| `hoi_quy.py` | hồi quy giá (tỷ VNĐ) | `hoi_quy_*` |
| `phan_cum.py` | K-Means, Elbow + Silhouette, profile cụm | `phan_cum_*` |
| `luat_ket_hop.py` | Apriori, luật có vế phải là phân khúc | `luat_ket_hop.csv` |
| `train_models.py` | RF (phân khúc), GBM (giá), K-Means | `models/*.joblib`, `models/meta.json` |
