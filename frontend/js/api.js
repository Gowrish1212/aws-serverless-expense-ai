async function apiFetch(path, options = {}) {
  const token = Auth.getIdToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: token } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${CONFIG.API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "API request failed");
  return data;
}

const API = {
  listExpenses: (params = "") => apiFetch(`/expenses${params}`),
  createExpense: (body) => apiFetch("/expenses", { method: "POST", body: JSON.stringify(body) }),
  deleteExpense: (sk) => apiFetch(`/expenses?sk=${encodeURIComponent(sk)}`, { method: "DELETE" }),

  listBudgets: (month) => apiFetch(`/budgets?month=${month}`),
  saveBudget: (body) => apiFetch("/budgets", { method: "POST", body: JSON.stringify(body) }),

  getUploadUrl: (filename, contentType) =>
    apiFetch("/receipts", {
      method: "POST",
      body: JSON.stringify({ filename, content_type: contentType }),
    }),
  getDownloadUrl: (key) => apiFetch(`/receipts?key=${encodeURIComponent(key)}`),

  getInsights: (month, question = "") =>
    apiFetch("/ai-insights", {
      method: "POST",
      body: JSON.stringify({ month, question }),
    }),

  getReportUrl: (month) => apiFetch(`/reports?month=${month}`),
};