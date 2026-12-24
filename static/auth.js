// Helpers compartidos de autenticacion para las pantallas estaticas.
// El token vive solo en sessionStorage: se borra al cerrar la pestana.
const AUTH_TOKEN_KEY = "tradeQuoteToken";

function getAuthToken() {
  return sessionStorage.getItem(AUTH_TOKEN_KEY) || "";
}

function setAuthToken(token) {
  sessionStorage.setItem(AUTH_TOKEN_KEY, token);
  updateAuthBar();
}

function clearAuthToken() {
  sessionStorage.removeItem(AUTH_TOKEN_KEY);
  updateAuthBar();
}

function readTokenSubject(token) {
  try {
    let payloadB64 = token.split(".")[0].replace(/-/g, "+").replace(/_/g, "/");
    payloadB64 += "=".repeat((4 - (payloadB64.length % 4)) % 4);
    const payload = JSON.parse(atob(payloadB64));
    return typeof payload.sub === "string" ? payload.sub : "";
  } catch (_err) {
    return "";
  }
}

async function authRequest(path, options = {}) {
  // Fusiona cabeceras sin pisar Content-Type ni otras cabeceras del llamador.
  const headers = { ...(options.headers || {}) };
  const method = String(options.method || "GET").toUpperCase();
  if (method === "POST") {
    const token = getAuthToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return fetch(path, { ...options, headers });
}

function showAuthMessage(text, isError = true) {
  const el = document.getElementById("auth-message");
  if (!el) return;
  el.textContent = text || "";
  el.className = isError ? "message error" : "message success";
}

function handleUnauthorized(error) {
  if (!error || error.status !== 401) return false;
  clearAuthToken();
  // No recarga la pagina ni limpia formularios: el usuario puede volver a entrar y reenviar.
  showAuthMessage("Session expired or not authenticated. Sign in and try again — your input is still here.");
  return true;
}

function updateAuthBar() {
  const statusEl = document.getElementById("auth-status");
  if (!statusEl) return;
  const loginForm = document.getElementById("auth-login-form");
  const logoutBtn = document.getElementById("auth-logout");
  const token = getAuthToken();
  const subject = token ? readTokenSubject(token) : "";
  statusEl.textContent = token
    ? `Signed in${subject ? ` as ${subject}` : ""}`
    : "Not signed in";
  if (loginForm) loginForm.hidden = Boolean(token);
  if (logoutBtn) logoutBtn.hidden = !token;
}

function initAuthBar() {
  const loginForm = document.getElementById("auth-login-form");
  const logoutBtn = document.getElementById("auth-logout");
  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      showAuthMessage("", false);
      try {
        const response = await authRequest("/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username: loginForm.elements.username.value,
            password: loginForm.elements.password.value,
          }),
        });
        const data = await response.json().catch(() => null);
        if (!response.ok) {
          const detail = data && typeof data.detail === "string" ? data.detail : `HTTP ${response.status}`;
          throw new Error(detail);
        }
        setAuthToken(data.access_token);
        loginForm.elements.password.value = "";
        showAuthMessage("Signed in.", false);
      } catch (err) {
        showAuthMessage(err.message || "Sign in failed");
      }
    });
  }
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearAuthToken();
      showAuthMessage("Signed out.", false);
    });
  }
  updateAuthBar();
}

document.addEventListener("DOMContentLoaded", initAuthBar);
