import axios from "axios";

const api = axios.create({
  baseURL: `${process.env.REACT_APP_BACKEND_URL}/api`,
  withCredentials: true,
  timeout: 45000,
});

// Access cookies last 30 minutes; the refresh cookie lasts 7 days. On a 401, refresh once (shared across
// concurrent requests) and replay the original call, so a judge or professional who spent 40 minutes on a
// form is not thrown out with "Not authenticated" when they finally press Send.
const NO_REFRESH = ["/auth/login", "/auth/register", "/auth/refresh", "/auth/logout", "/auth/forgot", "/auth/reset"];
let refreshing = null;

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const { config, response } = error;
    const url = config?.url || "";
    if (!response || response.status !== 401 || !config || config._retried || NO_REFRESH.some((p) => url.startsWith(p))) throw error;
    config._retried = true;
    try {
      refreshing = refreshing || api.post("/auth/refresh").finally(() => { refreshing = null; });
      await refreshing;
    } catch {
      throw error;
    }
    return api(config);
  },
);

export function formatApiError(e) {
  const detail = e?.response?.data?.detail;
  if (detail == null) {
    if (!e?.response && (e?.code === "ERR_NETWORK" || e?.code === "ECONNABORTED" || /network error|timeout/i.test(e?.message || ""))) {
      return "We couldn't reach the server (connection dropped or timed out). Please check your connection and try again.";
    }
    return e?.message || "Something went wrong. Please try again.";
  }
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((x) => (x && typeof x.msg === "string" ? x.msg : JSON.stringify(x))).join(" ");
  }
  if (typeof detail === "object" && typeof detail.msg === "string") return detail.msg;
  if (typeof detail === "object" && typeof detail.message === "string") return detail.message;
  return String(detail);
}

export default api;
