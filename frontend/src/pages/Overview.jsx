import { useState } from "react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, COLORS, LABELS } from "../api";
import { useApi } from "../useApi";
import { Card, Metric, Status, Table } from "../components";

export default function Overview() {
  const [tinh, setTinh] = useState([]);
  const state = useApi(() => api.overview(tinh), [tinh.join("|")]);
  const d = state.data;
  const toggle = (t) => setTinh((s) => (s.includes(t) ? s.filter((x) => x !== t) : [...s, t]));

  return (
    <>
      <h2>Tổng quan kho dữ liệu</h2>
      <Card title="Lọc tỉnh/thành (slice)">
        <select value="" onChange={(e) => e.target.value && toggle(e.target.value)}>
          <option value="">+ Thêm tỉnh...</option>
          {d?.tinh_list.filter((t) => !tinh.includes(t)).map((t) => <option key={t}>{t}</option>)}
        </select>
        <div className="chips">
          {tinh.length === 0 && <span className="muted">Đang xem tất cả</span>}
          {tinh.map((t) => <span key={t} className="chip" onClick={() => toggle(t)}>{t} ✕</span>)}
        </div>
      </Card>
      <Status state={state} />
      {d && (
        <>
          <div className="metrics">
            <Metric label="Số tin bán" value={d.kpi.so_tin.toLocaleString("vi-VN")} />
            <Metric label="Giá trung vị" value={`${d.kpi.gia_trung_vi} tỷ`} />
            <Metric label="Diện tích trung vị" value={`${d.kpi.dien_tich_trung_vi} m²`} />
            <Metric label="Đơn giá trung vị" value={`${d.kpi.don_gia_trung_vi} tr/m²`} />
          </div>
          <div className="grid2">
            <Card title="Số tin theo phân khúc giá">
              <ResponsiveContainer height={400}>
                <BarChart data={d.phan_khuc.map((r) => ({ ...r, nhan: LABELS[r.ten] }))}>
                  <XAxis dataKey="nhan" /><YAxis /><Tooltip />
                  <Bar dataKey="so_tin" name="Số tin">
                    {d.phan_khuc.map((r) => <Cell key={r.ten} fill={COLORS[r.ten]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Card>
            <Card title={`Top 15 ${d.top_don_gia.theo === "QuanHuyen" ? "quận/huyện" : "tỉnh"} theo đơn giá (tr/m²)`}>
              <ResponsiveContainer height={400}>
                <BarChart data={d.top_don_gia.rows} layout="vertical" margin={{ left: 40 }}>
                  <XAxis type="number" /><YAxis type="category" dataKey="ten" width={100} fontSize={12} interval={0} />
                  <Tooltip /><Bar dataKey="don_gia" name="tr/m²" fill="#6366f1" />
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </div>
          <Card title="Pivot: số tin theo tỉnh × phân khúc"><Table rows={d.pivot} /></Card>
        </>
      )}
    </>
  );
}
