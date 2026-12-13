import { useState } from "react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, COLORS, LABELS } from "../api";
import { useApi } from "../useApi";
import { Card, Metric, Status } from "../components";

const INIT = { TinhThanh: "Ha Noi", QuanHuyen: "Cau Giay", DienTich: 50, MatTien: "", DuongVao: "",
  SoTang: 4, SoPhongNgu: 3, SoPhongTam: "", TinhTrangPhapLy: "Co So Do So Hong",
  TinhTrangNoiThat: "Khong Ro", HuongNha: "Khong Ro", HuongBanCong: "Khong Ro" };
const NUMS = [["DienTich", "Diện tích (m²) *"], ["MatTien", "Mặt tiền (m)"], ["DuongVao", "Đường vào (m)"],
  ["SoTang", "Số tầng"], ["SoPhongNgu", "Phòng ngủ"], ["SoPhongTam", "Phòng tắm"]];

export default function Predict() {
  const meta = useApi(api.meta);
  const [form, setForm] = useState(INIT);
  const [res, setRes] = useState(null);
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  if (!meta.data) return <Status state={meta} />;
  const m = meta.data;
  const quanList = m.tinh_quan[form.TinhThanh] ?? [];

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setErr(null);
    // ô số trống -> null để backend tự điền median
    const body = { ...form };
    NUMS.forEach(([k]) => { body[k] = body[k] === "" ? null : Number(body[k]); });
    try { setRes(await api.predict(body)); } catch (ex) { setErr(ex.message); } finally { setBusy(false); }
  }

  const select = (k, label, opts) => (
    <label>{label}<select value={form[k]} onChange={set(k)}>{opts.map((o) => <option key={o}>{o}</option>)}</select></label>
  );

  return (
    <>
      <h2>Dự đoán giá nhà</h2>
      <Card>
        <form className="form" onSubmit={submit}>
          <label>Tỉnh/thành
            <select value={form.TinhThanh} onChange={(e) => {
              const t = e.target.value;
              setForm((f) => ({ ...f, TinhThanh: t, QuanHuyen: m.tinh_quan[t][0] }));
            }}>{Object.keys(m.tinh_quan).map((t) => <option key={t}>{t}</option>)}</select>
          </label>
          {select("QuanHuyen", "Quận/huyện", quanList)}
          {NUMS.map(([k, label]) => (
            <label key={k}>{label}
              <input type="number" step="any" min="0" required={k === "DienTich"} value={form[k]}
                     placeholder="Không rõ" onChange={set(k)} />
            </label>
          ))}
          {select("TinhTrangPhapLy", "Pháp lý", m.TinhTrangPhapLy)}
          {select("TinhTrangNoiThat", "Nội thất", m.TinhTrangNoiThat)}
          {select("HuongNha", "Hướng nhà", m.HuongNha)}
          {select("HuongBanCong", "Hướng ban công", m.HuongBanCong)}
          <button className="primary" disabled={busy}>{busy ? "Đang dự đoán..." : "Dự đoán"}</button>
        </form>
        <p className="muted small">Để trống ô số nếu không biết, model sẽ tự điền (median tập train).</p>
      </Card>
      {err && <p className="error">⚠ {err}</p>}
      {res && (
        <>
          <div className="metrics">
            <Metric label="Giá dự đoán (hồi quy GBM)" value={`${res.gia_ty} tỷ`} />
            <Metric label="Phân khúc (Random Forest)" value={LABELS[res.phan_khuc]}
                    sub={`${Math.round(res.xac_suat[res.phan_khuc] * 100)}% tin cậy`} />
            <Metric label="Đơn giá ước tính" value={`${res.don_gia_trieu_m2} tr/m²`} />
            <Metric label="Thuộc cụm (K-Means)" value={`Cụm ${res.cum}`} />
          </div>
          <div className="grid2">
            <Card title="Xác suất từng phân khúc">
              <ResponsiveContainer height={220}>
                <BarChart data={Object.entries(res.xac_suat).map(([k, v]) => ({ k, nhan: LABELS[k], p: v }))}>
                  <XAxis dataKey="nhan" /><YAxis domain={[0, 1]} /><Tooltip />
                  <Bar dataKey="p" name="Xác suất">
                    {Object.keys(res.xac_suat).map((k) => <Cell key={k} fill={COLORS[k]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Card>
            <Card title="Tham khảo khu vực">
              {res.tham_khao ? (
                <p>{res.tham_khao.so_tin} tin ở {form.QuanHuyen}, {form.TinhThanh}: giá trung vị{" "}
                  <b>{res.tham_khao.gia_trung_vi} tỷ</b>, đơn giá <b>{res.tham_khao.don_gia_trung_vi} tr/m²</b>.</p>
              ) : <p className="muted">Chưa có tin nào ở khu vực này.</p>}
              <p className="muted small">Dữ liệu gốc chỉ có giá 1–11.5 tỷ nên dự đoán luôn nằm trong khoảng này.</p>
            </Card>
          </div>
        </>
      )}
    </>
  );
}
