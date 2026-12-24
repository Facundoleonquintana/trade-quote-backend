const pricesBody = document.getElementById("prices-body");
const priceForm = document.getElementById("price-form");
const priceError = document.getElementById("price-error");
const priceSuccess = document.getElementById("price-success");
const priceSearchForm = document.getElementById("price-search-form");
const priceSearchError = document.getElementById("price-search-error");
const priceSearchResult = document.getElementById("price-search-result");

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

function renderPriceResult(item) {
  priceSearchResult.className = "result-box";
  priceSearchResult.innerHTML = `
    <p><strong>Name:</strong> ${escapeHtml(item.name ?? "")}</p>
    <p><strong>Unit price:</strong> ${escapeHtml(item.unit_price ?? "")}</p>
    <p><strong>Unit:</strong> ${escapeHtml(item.unit ?? "")}</p>
  `;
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
    handleUnauthorized(err);
    setMessage(priceError, err.message);
  }
});

priceSearchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage(priceSearchError, "");
  priceSearchResult.className = "result-box muted";
  priceSearchResult.textContent = "Searching...";

  const formData = new FormData(priceSearchForm);
  const name = String(formData.get("name") || "").trim();

  try {
    const item = await apiRequest(`/prices/${encodeURIComponent(name)}`);
    renderPriceResult(item);
  } catch (err) {
    priceSearchResult.className = "result-box muted";
    priceSearchResult.textContent = "No result.";
    setMessage(priceSearchError, err.message);
  }
});

document.getElementById("refresh-prices").addEventListener("click", loadPrices);

loadPrices();
