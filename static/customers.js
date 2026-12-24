const customersBody = document.getElementById("customers-body");
const customerForm = document.getElementById("customer-form");
const customerError = document.getElementById("customer-error");
const customerSuccess = document.getElementById("customer-success");
const customerSearchForm = document.getElementById("customer-search-form");
const customerSearchError = document.getElementById("customer-search-error");
const customerSearchResult = document.getElementById("customer-search-result");

function setMessage(el, text) {
  el.textContent = text || "";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDetail(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === "object") {
          const loc = Array.isArray(item.loc) ? item.loc.join(".") : "field";
          const msg = item.msg || "invalid value";
          return `${loc}: ${msg}`;
        }
        return String(item);
      })
      .join(" | ");
  }
  if (detail && typeof detail === "object") return JSON.stringify(detail);
  return "Unexpected error";
}

async function readResponseBody(response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      return await response.json();
    } catch (_err) {
      return null;
    }
  }
  try {
    return await response.text();
  } catch (_err) {
    return null;
  }
}

async function apiRequest(path, options) {
  const response = await authRequest(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options && options.headers) },
  });
  const body = await readResponseBody(response);
  if (!response.ok) {
    let message;
    if (body && typeof body === "object" && "detail" in body) {
      message = formatDetail(body.detail);
    } else if (typeof body === "string" && body.trim()) {
      message = body;
    } else {
      message = `Request failed (${response.status})`;
    }
    const error = new Error(`HTTP ${response.status}: ${message}`);
    error.status = response.status;
    throw error;
  }
  return body;
}

function renderCustomers(items) {
  if (!Array.isArray(items) || items.length === 0) {
    customersBody.innerHTML = '<tr><td colspan="4" class="muted">No customers yet.</td></tr>';
    return;
  }
  customersBody.innerHTML = items
    .map(
      (item) => `
      <tr>
        <td>${escapeHtml(item.name ?? "")}</td>
        <td>${escapeHtml(item.phone ?? "")}</td>
        <td>${escapeHtml(item.email ?? "")}</td>
        <td>${escapeHtml(item.address ?? "")}</td>
      </tr>`
    )
    .join("");
}

function renderCustomerResult(item) {
  customerSearchResult.className = "result-box";
  customerSearchResult.innerHTML = `
    <p><strong>Name:</strong> ${escapeHtml(item.name ?? "")}</p>
    <p><strong>Phone:</strong> ${escapeHtml(item.phone ?? "")}</p>
    <p><strong>Email:</strong> ${escapeHtml(item.email ?? "")}</p>
    <p><strong>Address:</strong> ${escapeHtml(item.address ?? "")}</p>
  `;
}

async function loadCustomers() {
  setMessage(customerError, "");
  try {
    const items = await apiRequest("/customers");
    renderCustomers(items);
  } catch (err) {
    renderCustomers([]);
    setMessage(customerError, err.message);
  }
}

customerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage(customerError, "");
  setMessage(customerSuccess, "");

  const formData = new FormData(customerForm);
  const payload = {
    name: String(formData.get("name") || "").trim(),
    phone: String(formData.get("phone") || "").trim(),
    email: String(formData.get("email") || "").trim(),
    address: String(formData.get("address") || "").trim(),
  };

  try {
    await apiRequest("/customers", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    customerForm.reset();
    setMessage(customerSuccess, "Customer created.");
    await loadCustomers();
  } catch (err) {
    handleUnauthorized(err);
    setMessage(customerError, err.message);
  }
});

customerSearchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage(customerSearchError, "");
  customerSearchResult.className = "result-box muted";
  customerSearchResult.textContent = "Searching...";

  const formData = new FormData(customerSearchForm);
  const name = String(formData.get("name") || "").trim();

  try {
    const item = await apiRequest(`/customers/${encodeURIComponent(name)}`);
    renderCustomerResult(item);
  } catch (err) {
    customerSearchResult.className = "result-box muted";
    customerSearchResult.textContent = "No result.";
    setMessage(customerSearchError, err.message);
  }
});

document.getElementById("refresh-customers").addEventListener("click", loadCustomers);

loadCustomers();
