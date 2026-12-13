// Gói các lời gọi API backend FastAPI
async function request(path, options) {
  const res = await fetch(`/api${path}`, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Lỗi ${res.status}`);
  }
  return res.json();
}

export const api = {
  meta: () => request("/meta"),
  overview: (tinh = []) => request("/overview?" + tinh.map((t) => `tinh=${encodeURIComponent(t)}`).join("&")),
  predict: (house) => request("/predict", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(house),
  }),
  clusters: () => request("/clusters"),
  rules: (minConf) => request(`/rules?min_conf=${minConf}`),
  evaluation: () => request("/evaluation"),
  image: (name) => `/api/images/${name}`,
};

export const LABELS = { Thap: "Thấp", "Trung Binh": "Trung bình", Kha: "Khá", Cao: "Cao" };
export const COLORS = { Thap: "#3b82f6", "Trung Binh": "#10b981", Kha: "#f59e0b", Cao: "#ef4444" };
