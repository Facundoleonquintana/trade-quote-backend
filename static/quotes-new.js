const customerSelect = document.getElementById("customer-select");
const quoteLines = document.getElementById("quote-lines");
const quoteForm = document.getElementById("quote-form");
const addLineButton = document.getElementById("add-line");
const reloadDataButton = document.getElementById("reload-data");
const quoteError = document.getElementById("quote-error");
const quoteSuccess = document.getElementById("quote-success");
const quoteResult = document.getElementById("quote-result");

let priceItems = [];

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

function priceLabel(item) {
  return `${item.name} (${item.unit_price} / ${item.unit})`;
}

function fillCustomerSelect(customers) {
  if (!Array.isArray(customers) || customers.length === 0) {
    customerSelect.innerHTML = '<option value="">No customers available</option>';
    return;
  }
  const options = ['<option value="">Select a customer</option>'];
  for (const customer of customers) {
    const name = String(customer.name ?? "");
    options.push(`<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`);
  }
  customerSelect.innerHTML = options.join("");
}

function updateLinePriceOptions() {
  const selects = quoteLines.querySelectorAll('select[name="price_name"]');
  for (const select of selects) {
    const current = select.value;
    const options = ['<option value="">Select a price item</option>'];
    for (const item of priceItems) {
      const name = String(item.name ?? "");
      options.push(`<option value="${escapeHtml(name)}">${escapeHtml(priceLabel(item))}</option>`);
    }
    select.innerHTML = options.join("");
    if (current && priceItems.some((item) => item.name === current)) {
      select.value = current;
    }
  }
}

function addLine(defaults) {
  const row = document.createElement("div");
  row.className = "quote-line";
  row.innerHTML = `
    <label>Price item
      <select name="price_name" required></select>
    </label>
    <label>Quantity
      <input name="quantity" type="number" min="0" step="any" required placeholder="e.g. 10" />
    </label>
    <button type="button" class="btn secondary remove-line">Remove</button>
  `;
  quoteLines.appendChild(row);
  updateLinePriceOptions();
  const select = row.querySelector('select[name="price_name"]');
  const quantity = row.querySelector('input[name="quantity"]');
  if (defaults && defaults.name) select.value = defaults.name;
  if (defaults && defaults.quantity !== undefined) quantity.value = String(defaults.quantity);
}

function ensureAtLeastOneLine() {
  if (quoteLines.querySelectorAll(".quote-line").length === 0) {
    addLine();
  }
}

function renderQuoteResult(quote) {
  const customer = quote && quote.customer ? quote.customer : {};
  const lines = Array.isArray(quote && quote.lines) ? quote.lines : [];
  const linesHtml = lines.length
    ? `<table>
        <thead><tr><th>Name</th><th>Unit</th><th>Quantity</th><th>Subtotal</th></tr></thead>
        <tbody>
          ${lines
            .map(
              (line) => `
            <tr>
              <td>${escapeHtml(line.name ?? "")}</td>
              <td>${escapeHtml(line.unit ?? "")}</td>
              <td>${escapeHtml(line.quantity ?? "")}</td>
              <td>${escapeHtml(line.subtotal ?? "")}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`
    : '<p class="muted">No lines.</p>';

  quoteResult.className = "result-box";
  quoteResult.innerHTML = `
    <p><strong>Customer:</strong> ${escapeHtml(customer.name ?? "")}</p>
    <p><strong>Total:</strong> ${escapeHtml(quote && quote.total !== undefined ? quote.total : "")}</p>
    <div class="table-wrap">${linesHtml}</div>
  `;
}

async function loadFormData() {
  setMessage(quoteError, "");
  try {
    const [customers, prices] = await Promise.all([
      apiRequest("/customers"),
      apiRequest("/prices"),
    ]);
    fillCustomerSelect(customers);
    priceItems = Array.isArray(prices) ? prices : [];
    updateLinePriceOptions();
    ensureAtLeastOneLine();
  } catch (err) {
    fillCustomerSelect([]);
    priceItems = [];
    updateLinePriceOptions();
    ensureAtLeastOneLine();
    setMessage(quoteError, err.message);
  }
}

function collectQuotePayload() {
  const rows = Array.from(quoteLines.querySelectorAll(".quote-line"));
  return {
    customer_name: String(customerSelect.value || "").trim(),
    items: rows.map((row) => {
      const name = String(row.querySelector('select[name="price_name"]').value || "").trim();
      const quantityValue = row.querySelector('input[name="quantity"]').value;
      return {
        name,
        quantity: quantityValue === "" ? "" : Number(quantityValue),
      };
    }),
  };
}

quoteForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage(quoteError, "");
  setMessage(quoteSuccess, "");

  const payload = collectQuotePayload();

  try {
    const quote = await apiRequest("/quotes", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    renderQuoteResult(quote);
    setMessage(quoteSuccess, "Quote created.");
  } catch (err) {
    handleUnauthorized(err);
    setMessage(quoteError, err.message);
  }
});

addLineButton.addEventListener("click", () => {
  addLine();
});

reloadDataButton.addEventListener("click", async () => {
  setMessage(quoteSuccess, "");
  await loadFormData();
});

quoteLines.addEventListener("click", (event) => {
  const button = event.target.closest(".remove-line");
  if (!button) return;
  const row = button.closest(".quote-line");
  if (row) row.remove();
  ensureAtLeastOneLine();
});

loadFormData();
