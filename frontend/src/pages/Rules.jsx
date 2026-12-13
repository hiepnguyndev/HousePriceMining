import { useState } from "react";
import { api } from "../api";
import { useApi } from "../useApi";
import { Card, Status, Table } from "../components";

export default function Rules() {
  const [minConf, setMinConf] = useState(0.5);
  const state = useApi(() => api.rules(minConf), [minConf]);
  return (
    <>
      <h2>Luật kết hợp (Apriori)</h2>
      <Card>
        <label className="inline">Confidence tối thiểu: <b>{minConf.toFixed(2)}</b>
          <input type="range" min="0.5" max="1" step="0.05" value={minConf}
                 onChange={(e) => setMinConf(Number(e.target.value))} />
        </label>
        <Status state={state} />{state.data && <Table rows={state.data} />}
        <p className="muted small">support: tỷ lệ tin chứa cả 2 vế · confidence: P(Thì | Nếu) · lift &gt; 1: liên hệ dương</p>
      </Card>
    </>
  );
}
