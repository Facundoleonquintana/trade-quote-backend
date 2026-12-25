const quotesBody = document.getElementById("quotes-body");
const quotesError = document.getElementById("quotes-error");
const quoteDetail = document.getElementById("quote-detail");
const quoteDetailError = document.getElementById("quote-detail-error");
const quotePdfLink = document.getElementById("quote-pdf-link");
const refreshQuotesButton = document.getElementById("refresh-quotes");
const quoteFilterForm = document.getElementById("quote-filter-form");
const quoteFilterCustomer = document.getElementById("quote-filter-customer");
const quoteFilterClear = document.getElementById("quote-filter-clear");

let quotes = [];
let selectedQuoteNumber = null;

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

function getQuoteNumber(quote, index) {
  // Usa campo numérico explícito si el JSON lo trae; si no, usa índice 1-based.
  const explicit = quote && (quote.quote_number ?? quote.number ?? quote.id);
  if (Number.isInteger(explicit) && explicit > 0) {
    return explicit;
  }
  return index + 1;
}

function isValidQuoteNumber(value) {
  return Number.isInteger(value) && value > 0;
}

function formatCreatedAt(value) {
  if (!value) return "?";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString();
}

function hidePdfLink() {
  quotePdfLink.classList.add("is-hidden");
  quotePdfLink.setAttribute("aria-disabled", "true");
  quotePdfLink.removeAttribute("href");
  quotePdfLink.removeAttribute("download");
  quotePdfLink.tabIndex = -1;
}

function showPdfLink(quoteNumber) {
  quotePdfLink.href = `/quotes/${quoteNumber}/pdf`;
  quotePdfLink.setAttribute("download", `quote-${quoteNumber}.pdf`);
  quotePdfLink.classList.remove("is-hidden");
  quotePdfLink.setAttribute("aria-disabled", "false");
  quotePdfLink.tabIndex = 0;
}

function renderQuotes(items) {
  if (!Array.isArray(items) || items.length === 0) {
    quotesBody.innerHTML = '<tr><td colspan="6" class="muted">No quotes yet.</td></tr>';
    return;
  }

  quotesBody.innerHTML = items
    .map((quote, index) => {
      const quoteNumber = getQuoteNumber(quote, index);
      const customerName = quote && quote.customer ? quote.customer.name : (quote ? quote.customer_name : "");
      const total = quote ? quote.total : "";
      const createdAt = quote ? quote.created_at : "";
      const createdBy = quote && quote.created_by ? quote.created_by : "?";
      const valid = isValidQuoteNumber(quoteNumber);
      const action = valid
        ? `<button type="button" class="btn secondary btn-small" data-quote-number="${quoteNumber}">View</button>`
        : '<span class="muted">Invalid number</span>';
      return `
        <tr>
          <td>${escapeHtml(quoteNumber)}</td>
          <td>${escapeHtml(customerName ?? "")}</td>
          <td>${escapeHtml(total ?? "")}</td>
          <td>${escapeHtml(formatCreatedAt(createdAt))}</td>
          <td>${escapeHtml(createdBy ?? "?")}</td>
          <td>${action}</td>
        </tr>`;
    })
    .join("");
}

function renderQuoteDetail(quote, quoteNumber) {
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

  quoteDetail.className = "result-box";
  quoteDetail.innerHTML = `
    <p><strong>Quote #:</strong> ${escapeHtml(quoteNumber)}</p>
    <p><strong>Customer:</strong> ${escapeHtml(customer.name ?? "")}</p>
    <p><strong>Email:</strong> ${escapeHtml(customer.email ?? "")}</p>
    <p><strong>Phone:</strong> ${escapeHtml(customer.phone ?? "")}</p>
    <p><strong>Address:</strong> ${escapeHtml(customer.address ?? "")}</p>
    <p><strong>Created:</strong> ${escapeHtml(formatCreatedAt(quote && quote.created_at))}</p>
    <p><strong>Created by:</strong> ${escapeHtml((quote && quote.created_by) || "?")}</p>
    <p><strong>Total:</strong> ${escapeHtml(quote && quote.total !== undefined ? quote.total : "")}</p>
    <div class="table-wrap">${linesHtml}</div>
  `;
}

function clearSelection(message) {
  selectedQuoteNumber = null;
  hidePdfLink();
  quoteDetail.className = "result-box muted";
  quoteDetail.textContent = message || "Select a quote to see details.";
}

async function selectQuoteByNumber(quoteNumber) {
  setMessage(quoteDetailError, "");
  // Limpia el estado previo antes de cargar para no dejar PDF/selección vieja ante error.
  hidePdfLink();
  if (!isValidQuoteNumber(quoteNumber)) {
    clearSelection("Invalid quote selection.");
    setMessage(quoteDetailError, "HTTP 404: quote not found");
    return;
  }

  try {
    const quote = await apiRequest(`/quotes/${encodeURIComponent(quoteNumber)}`);
    selectedQuoteNumber = quoteNumber;
    renderQuoteDetail(quote, quoteNumber);
    showPdfLink(quoteNumber);
  } catch (err) {
    handleUnauthorized(err);
    clearSelection("Quote not found.");
    setMessage(quoteDetailError, err.message);
  }
}

function buildQuotesHistoryPath() {
  const params = new URLSearchParams();
  const customer = quoteFilterCustomer ? quoteFilterCustomer.value.trim() : "";
  // Omite customer vacío para no enviar ?customer=&limit=50.
  if (customer) params.set("customer", customer);
  params.set("limit", "50");
  const query = params.toString();
  return query ? `/quotes/history?${query}` : "/quotes/history";
}

async function loadQuotes() {
  setMessage(quotesError, "");
  setMessage(quoteDetailError, "");
  try {
    const data = await apiRequest(buildQuotesHistoryPath());
    quotes = Array.isArray(data) ? data : [];
    renderQuotes(quotes);

    if (quotes.length === 0) {
      clearSelection("No quotes yet.");
      return;
    }

    // Mantiene la selección si todavía existe; si no, limpia.
    if (selectedQuoteNumber !== null) {
      const stillExists = quotes.some((quote, i) => getQuoteNumber(quote, i) === selectedQuoteNumber);
      if (stillExists) {
        await selectQuoteByNumber(selectedQuoteNumber);
      } else {
        clearSelection("Select a quote to see details.");
      }
    } else {
      clearSelection("Select a quote to see details.");
    }
  } catch (err) {
    handleUnauthorized(err);
    quotes = [];
    renderQuotes([]);
    clearSelection("Could not load quotes.");
    setMessage(quotesError, err.message);
  }
}

quotesBody.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-quote-number]");
  if (!button) return;
  const quoteNumber = Number(button.dataset.quoteNumber);
  void selectQuoteByNumber(quoteNumber);
});

refreshQuotesButton.addEventListener("click", () => {
  void loadQuotes();
});

if (quoteFilterForm) {
  quoteFilterForm.addEventListener("submit", (event) => {
    event.preventDefault();
    void loadQuotes();
  });
}

if (quoteFilterClear) {
  quoteFilterClear.addEventListener("click", () => {
    if (quoteFilterCustomer) quoteFilterCustomer.value = "";
    void loadQuotes();
  });
}

hidePdfLink();
void loadQuotes();
