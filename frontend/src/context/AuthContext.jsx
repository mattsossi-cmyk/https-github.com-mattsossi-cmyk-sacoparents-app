import { createContext, useContext, useEffect, useRef, useState } from "react";
import api from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const signedIn = useRef(false); // a login/register that finishes before the initial /auth/me must not be undone by its late result

  useEffect(() => {
    if (window.location.hash?.includes("session_id=")) { setLoading(false); return; }
    api.get("/auth/me")
      .then((r) => { if (!signedIn.current) setUser(r.data); })
      .catch(() => { if (!signedIn.current) setUser(null); })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    signedIn.current = true;
    setUser(data);
    return data;
  };

  const register = async (payload) => {
    const { data } = await api.post("/auth/register", payload);
    signedIn.current = true;
    setUser(data);
    return data;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      setUser(null);
    }
  };

  const refresh = () => api.get("/auth/me").then((r) => { signedIn.current = true; setUser(r.data); }).catch(() => setUser(null));

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
