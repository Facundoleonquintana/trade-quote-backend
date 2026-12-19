const healthStatus = document.getElementById("health-status");
const healthError = document.getElementById("health-error");
const pricesBody = document.getElementById("prices-body");
const customersBody = document.getElementById("customers-body");
const priceForm = document.getElementById("price-form");
const customerForm = document.getElementById("customer-form");
const priceError = document.getElementById("price-error");
const customerError = document.getElementById("customer-error");
const priceSuccess = document.getElementById("price-success");
const customerSuccess = document.getElementById("customer-success");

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
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options && options.headers) },
    ...options,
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
    throw new Error(`HTTP ${response.status}: ${message}`);
  }
  return body;
}

async function loadHealth() {
  setMessage(healthError, "");
  healthStatus.textContent = "Checking...";
  healthStatus.className = "badge";
  try {
    const data = await apiRequest("/health");
    const ok = data && data.status === "ok";
    healthStatus.textContent = ok ? "ok" : "unknown";
    healthStatus.className = ok ? "badge ok" : "badge bad";
  } catch (err) {
    healthStatus.textContent = "error";
    healthStatus.className = "badge bad";
    setMessage(healthError, err.message);
  }
}

function renderPrices(items) {
  if (!Array.isArray(items) || items.length === 0) {
    pricesBody.innerHTML = '<tr><td colspan="3" class="muted">No prices yet.</td></tr>';
    return;
  }
  pricesBody.innerHTML = items
    .map(
      (item) => `
      <tr>
        <td>${escapeHtml(item.name ?? "")}</td>
        <td>${escapeHtml(item.unit_price ?? "")}</td>
        <td>${escapeHtml(item.unit ?? "")}</td>
      </tr>`
    )
    .join("");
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

async function loadPrices() {
  setMessage(priceError, "");
  try {
    const items = await apiRequest("/prices");
    renderPrices(items);
  } catch (err) {
    renderPrices([]);
    setMessage(priceError, err.message);
  }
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

priceForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage(priceError, "");
  setMessage(priceSuccess, "");

  const formData = new FormData(priceForm);
  const payload = {
    name: String(formData.get("name") || "").trim(),
    unit_price: Number(formData.get("unit_price")),
    unit: String(formData.get("unit") || "").trim(),
  };

  try {
    await apiRequest("/prices", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    priceForm.reset();
    setMessage(priceSuccess, "Price created.");
    await loadPrices();
  } catch (err) {
    setMessage(priceError, err.message);
  }
});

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
    setMessage(customerError, err.message);
  }
});

document.getElementById("refresh-health").addEventListener("click", loadHealth);
document.getElementById("refresh-prices").addEventListener("click", loadPrices);
document.getElementById("refresh-customers").addEventListener("click", loadCustomers);

loadHealth();
loadPrices();
loadCustomers();
