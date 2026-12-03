/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import {
  clearAuthTokens,
  getAccessToken,
  getCurrentUser,
  getRefreshToken,
  loginUser,
  logoutUser,
  registerUser,
} from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState(() => getAccessToken());
  const [refreshToken, setRefreshToken] = useState(() => getRefreshToken());
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(() => Boolean(getAccessToken()));

  const syncTokensFromStorage = useCallback(() => {
    setAccessToken(getAccessToken());
    setRefreshToken(getRefreshToken());
  }, []);

  useEffect(() => {
    let isCancelled = false;
    const currentAccess = getAccessToken();

    if (!currentAccess) {
      return undefined;
    }

    getCurrentUser()
      .then((userData) => {
        if (!isCancelled) {
          setUser(userData);
          syncTokensFromStorage();
        }
      })
      .catch(() => {
        if (!isCancelled) {
          clearAuthTokens();
          syncTokensFromStorage();
          setUser(null);
        }
      })
      .finally(() => {
        if (!isCancelled) {
          setIsLoading(false);
        }
      });

    return () => {
      isCancelled = true;
    };
  }, [syncTokensFromStorage]);

  const login = useCallback(async ({ email, password }) => {
    const data = await loginUser({ email, password });
    setAccessToken(data.accessToken || getAccessToken());
    setRefreshToken(data.refreshToken || getRefreshToken());
    if (data.user) {
      setUser((prev) => ({ ...(prev || {}), ...data.user }));
    }
    return data;
  }, []);

  const register = useCallback(
    async ({ email, password, displayName, acceptedTerms }) => {
      const regData = await registerUser({ email, password, displayName, acceptedTerms });
      const loginData = await login({ email, password });
      if (regData?.user) {
        setUser(regData.user);
      }
      return loginData;
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } finally {
      setAccessToken(null);
      setRefreshToken(null);
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      accessToken,
      refreshToken,
      isAuthenticated: Boolean(accessToken),
      isLoading,
      login,
      register,
      logout,
      syncTokensFromStorage,
    }),
    [user, accessToken, refreshToken, isLoading, login, register, logout, syncTokensFromStorage],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}

export default AuthContext;

