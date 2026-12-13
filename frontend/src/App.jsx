import { useState } from "react";
import Overview from "./pages/Overview.jsx";
import Predict from "./pages/Predict.jsx";
import Clusters from "./pages/Clusters.jsx";
import Rules from "./pages/Rules.jsx";
import Evaluation from "./pages/Evaluation.jsx";

const PAGES = [
  { key: "overview", label: "📊 Tổng quan kho", el: <Overview /> },
  { key: "predict", label: "🔮 Dự đoán giá", el: <Predict /> },
  { key: "clusters", label: "🧩 Phân cụm", el: <Clusters /> },
  { key: "rules", label: "🔗 Luật kết hợp", el: <Rules /> },
  { key: "eval", label: "📈 Đánh giá model", el: <Evaluation /> },
];

export default function App() {
  const [page, setPage] = useState("overview");
  return (
    <div className="layout">
      <aside>
        <h1>🏠 Khai phá<br />giá nhà VN</h1>
        <nav>{PAGES.map((p) => (
          <button key={p.key} className={page === p.key ? "active" : ""} onClick={() => setPage(p.key)}>{p.label}</button>
        ))}</nav>
        <p className="muted small">Kho: Fact_TinBan + 5 Dim<br />Model: RF, GBM, K-Means, Apriori</p>
      </aside>
      <main>{PAGES.find((p) => p.key === page).el}</main>
    </div>
  );
}
