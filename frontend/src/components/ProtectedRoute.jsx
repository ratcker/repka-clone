import { useEffect } from "react";
import { getAccessToken } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";

function defaultNavigate(path) {
  window.location.assign(path);
}

function ProtectedRoute({ children, navigate = defaultNavigate }) {
  const auth = useAuth();
  const isAuthenticated = auth ? auth.isAuthenticated : Boolean(getAccessToken());

  useEffect(() => {
    if (!isAuthenticated) {
      navigate("/login");
    }
  }, [isAuthenticated, navigate]);

  if (!isAuthenticated) {
    return (
      <main className="profile-main" aria-live="polite">
        <p>Для просмотра страницы необходимо войти. Переходим на страницу входа…</p>
      </main>
    );
  }

  return children;
}

export default ProtectedRoute;

