import { api } from "../api";
import { useApi } from "../useApi";
import { Card, Status, Table } from "../components";

export default function Evaluation() {
  const state = useApi(api.evaluation);
  return (
    <>
      <h2>Đánh giá model</h2>
      <Status state={state} />
      <div className="grid2">
        <Card title="Phân lớp phân khúc giá">
          {state.data && <Table rows={state.data.phan_lop} />}
          <img src={api.image("phan_lop_confusion.png")} alt="confusion" />
          <img src={api.image("phan_lop_feature_importance.png")} alt="importance" />
        </Card>
        <Card title="Hồi quy giá (tỷ VNĐ)">
          {state.data && <Table rows={state.data.hoi_quy} />}
          <img src={api.image("hoi_quy_thuc_vs_du_doan.png")} alt="thuc vs du doan" />
        </Card>
      </div>
    </>
  );
}
