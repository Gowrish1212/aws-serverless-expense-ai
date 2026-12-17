const currentMonth = new Date().toISOString().slice(0, 7);
const today = new Date().toISOString().slice(0, 10);

let authMode = "login"; // login | signup | confirm

document.getElementById("tx-date").value = today;
document.getElementById("budget-month").value = currentMonth;
document.getElementById("insight-month").value = currentMonth;
document.getElementById("filter-month").value = currentMonth;

function showApp() {
  document.getElementById("auth-section").classList.add("hidden");
  document.getElementById("app-section").classList.remove("hidden");
  document.getElementById("user-controls").classList.remove("hidden");
  document.getElementById("user-email").textContent = Auth.getEmail() || "";
  loadTransactions();
  loadBudgets();
}

function showAuth() {
  document.getElementById("auth-section").classList.remove("hidden");
  document.getElementById("app-section").classList.add("hidden");
  document.getElementById("user-controls").classList.add("hidden");
}

document.getElementById("auth-toggle-link").addEventListener("click", (e) => {
  e.preventDefault();
  authMode = authMode === "login" ? "signup" : "login";
  document.getElementById("auth-title").textContent = authMode === "login" ? "Sign In" : "Create Account";
  document.getElementById("auth-submit-btn").textContent = authMode === "login" ? "Login" : "Sign Up";
  document.getElementById("auth-code").classList.add("hidden");
  document.getElementById("auth-toggle-text").textContent =
    authMode === "login" ? "New here?" : "Already have an account?";
  document.getElementById("auth-toggle-link").textContent =
    authMode === "login" ? "Create an account" : "Sign in";
});

document.getElementById("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("auth-email").value.trim();
  const password = document.getElementById("auth-password").value;
  const code = document.getElementById("auth-code").value.trim();
  const msg = document.getElementById("auth-message");

  try {
    if (authMode === "signup") {
      await Auth.signUp(email, password);
      authMode = "confirm";
      document.getElementById("auth-code").classList.remove("hidden");
      document.getElementById("auth-submit-btn").textContent = "Verify Email";
      msg.textContent = "Verification code sent to your email.";
    } else if (authMode === "confirm") {
      await Auth.confirmSignUp(email, code);
      msg.textContent = "Account verified! Please sign in.";
      authMode = "login";
      document.getElementById("auth-code").classList.add("hidden");
      document.getElementById("auth-submit-btn").textContent = "Login";
    } else {
      await Auth.login(email, password);
      showApp();
    }
  } catch (err) {
    msg.textContent = err.message;
  }
});

document.getElementById("logout-btn").addEventListener("click", () => {
  Auth.logout();
  showAuth();
});

async function loadTransactions() {
  const month = document.getElementById("filter-month").value;
  const q = document.getElementById("filter-search").value.trim();
  const query = `?month=${encodeURIComponent(month)}${q ? `&q=${encodeURIComponent(q)}` : ""}`;

  const data = await API.listExpenses(query);
  const items = data.items || [];

  let income = 0;
  let expense = 0;
  const tbody = document.getElementById("tx-tbody");
  tbody.innerHTML = "";

  items.forEach((item) => {
    const amt = Number(item.amount || 0);
    if (item.tx_type === "income") income += amt;
    else expense += amt;

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${item.date}</td>
      <td class="${item.tx_type === "income" ? "badge-income" : "badge-expense"}">${item.tx_type}</td>
      <td>${item.category}</td>
      <td>${item.description}</td>
      <td>₹${amt.toFixed(2)}</td>
      <td>${item.receipt_key ? `<a href="#" onclick="viewReceipt('${item.receipt_key}');return false;">View</a>` : "—"}</td>
      <td><button class="btn danger" onclick="deleteTx('${item.SK}')">Delete</button></td>
    `;
    tbody.appendChild(tr);
  });

  document.getElementById("kpi-income").textContent = `₹${income.toFixed(2)}`;
  document.getElementById("kpi-expense").textContent = `₹${expense.toFixed(2)}`;
  document.getElementById("kpi-savings").textContent = `₹${(income - expense).toFixed(2)}`;
}

async function viewReceipt(key) {
  const data = await API.getDownloadUrl(key);
  window.open(data.download_url, "_blank");
}

async function deleteTx(sk) {
  await API.deleteExpense(sk);
  loadTransactions();
}

document.getElementById("tx-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("tx-receipt");
  let receiptKey = "";

  if (fileInput.files.length > 0) {
    const file = fileInput.files[0];
    const presign = await API.getUploadUrl(file.name, file.type || "application/octet-stream");
    await fetch(presign.upload_url, {
      method: "PUT",
      headers: { "Content-Type": file.type || "application/octet-stream" },
      body: file,
    });
    receiptKey = presign.receipt_key;
  }

  await API.createExpense({
    tx_type: document.getElementById("tx-type").value,
    amount: parseFloat(document.getElementById("tx-amount").value),
    category: document.getElementById("tx-category").value.trim(),
    description: document.getElementById("tx-desc").value.trim(),
    date: document.getElementById("tx-date").value,
    receipt_key: receiptKey,
  });

  e.target.reset();
  document.getElementById("tx-date").value = today;
  loadTransactions();
});

async function loadBudgets() {
  const month = document.getElementById("budget-month").value;
  const data = await API.listBudgets(month);
  const list = document.getElementById("budget-list");
  list.innerHTML = "";
  (data.items || []).forEach((b) => {
    const li = document.createElement("li");
    li.innerHTML = `<span>${b.category} (${b.month})</span><strong>₹${Number(b.limit_amount).toFixed(2)}</strong>`;
    list.appendChild(li);
  });
}

document.getElementById("budget-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await API.saveBudget({
    month: document.getElementById("budget-month").value,
    category: document.getElementById("budget-category").value.trim(),
    limit_amount: parseFloat(document.getElementById("budget-limit").value),
  });
  e.target.reset();
  document.getElementById("budget-month").value = currentMonth;
  loadBudgets();
});

document.getElementById("filter-btn").addEventListener("click", loadTransactions);

document.getElementById("generate-insight-btn").addEventListener("click", async () => {
  const month = document.getElementById("insight-month").value;
  const box = document.getElementById("ai-output");
  box.textContent = "Analyzing with Amazon Bedrock...";
  try {
    const res = await API.getInsights(month);
    box.textContent = res.insight;
  } catch (err) {
    box.textContent = `Error: ${err.message}`;
  }
});

document.getElementById("ask-ai-btn").addEventListener("click", async () => {
  const month = document.getElementById("insight-month").value;
  const question = document.getElementById("ai-question").value.trim();
  if (!question) return;
  const box = document.getElementById("ai-output");
  box.textContent = "Asking Amazon Bedrock...";
  try {
    const res = await API.getInsights(month, question);
    box.textContent = res.insight;
  } catch (err) {
    box.textContent = `Error: ${err.message}`;
  }
});

document.getElementById("download-report-btn").addEventListener("click", async () => {
  const month = document.getElementById("insight-month").value;
  const res = await API.getReportUrl(month);
  window.open(res.download_url, "_blank");
});

if (Auth.isLoggedIn()) showApp();
else showAuth();