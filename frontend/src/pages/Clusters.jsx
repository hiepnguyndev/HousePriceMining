import { api } from "../api";
import { useApi } from "../useApi";
import { Card, Status, Table } from "../components";

export default function Clusters() {
  const state = useApi(api.clusters);
  return (
    <>
      <h2>Phân cụm K-Means (k = 4)</h2>
      <Card title="Hồ sơ từng cụm (giá trị trung vị, % = tỷ lệ phân khúc trong cụm)">
        <Status state={state} />{state.data && <Table rows={state.data} />}
      </Card>
      <div className="grid2">
        <Card title="Diện tích vs đơn giá"><img src={api.image("phan_cum_scatter.png")} alt="scatter" /></Card>
        <Card title="Chọn k: Elbow & Silhouette"><img src={api.image("phan_cum_chon_k.png")} alt="chon k" /></Card>
      </div>
    </>
  );
}
