const healthStatus = document.getElementById("health-status");
const healthError = document.getElementById("health-error");

function setMessage(el, text) {
  el.textContent = text || "";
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

document.getElementById("refresh-health").addEventListener("click", loadHealth);

loadHealth();
