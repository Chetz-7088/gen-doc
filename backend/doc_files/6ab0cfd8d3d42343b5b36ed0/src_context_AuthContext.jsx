/**
 * Authentication context provider and hook for the InsightIQ application.
 *
 * This module defines a React context that stores the current authenticated user,
 * the list of accessible modules, product configuration, and related state.
 * It also provides helper functions to log in, log out, and react to unauthorized
 * events emitted by the application.
 *
 * @module src/context/AuthContext
 */

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, loadProductConfig } from "../api/client";

/**
 * React context that holds authentication related data.
 *
 * @type {React.Context<null|{
 *   user: object|null,
 *   modules: Array<object>,
 *   productConfig: {productName:string, productVersion:string},
 *   mustChangePassword: boolean,
 *   loading: boolean,
 *   login: function,
 *   logout: function,
 *   setMustChangePassword: function
 * }>}
 */
const AuthContext = createContext(null);

/**
 * Merge server-provided module definitions with locally configured modules.
 *
 * The server returns a list of modules with a unique `key`. The local configuration
 * may contain additional UI‑specific properties (e.g., `rank`). This function
 * combines the two sources, keeping only modules that exist on the server,
 * overriding server properties with any matching local configuration, and finally
 * sorting the result by the `rank` property.
 *
 * @param {Array<{key:string, [prop:string]:any}>} serverModules - Modules returned from the API.
 * @param {Array<{key:string, [prop:string]:any}>} configuredModules - Modules defined in the product config.
 * @returns {Array<object>} Sorted array of merged module objects.
 *
 * @example
 * const merged = mergeModules(
 *   [{ key: "dashboard", name: "Dashboard" }],
 *   [{ key: "dashboard", rank: 1 }]
 * );
 * // merged => [{ key: "dashboard", name: "Dashboard", rank: 1 }]
 */
function mergeModules(serverModules, configuredModules) {
  // Build a map for quick lookup of server modules by their key.
  const serverMap = new Map(
    serverModules.map((module) => [module.key, module]),
  );

  // Keep only configured modules that also exist on the server,
  // merge their properties, and sort by rank.
  return configuredModules
    .filter((item) => serverMap.has(item.key))
    .map((item) => ({ ...serverMap.get(item.key), ...item }))
    .sort((a, b) => a.rank - b.rank);
}

/**
 * Provider component that supplies authentication state to its descendants.
 *
 * It loads the product configuration and, if a token is present, restores the
 * current user session. It also listens for a custom `insightiq:unauthorized`
 * event to clear the authentication state.
 *
 * @param {{children: React.ReactNode}} props - Component props.
 * @returns {JSX.Element} The context provider wrapping the supplied children.
 *
 * @example
 * <AuthProvider>
 *   <App />
 * </AuthProvider>
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [modules, setModules] = useState([]);
  const [productConfig, setProductConfig] = useState({
    productName: "InsightIQ",
    productVersion: "1.0.0",
  });
  const [mustChangePassword, setMustChangePassword] = useState(false);
  const [loading, setLoading] = useState(true);

  // Initial load: fetch product config and restore session if a token exists.
  useEffect(() => {
    const restore = async () => {
      try {
        const config = await loadProductConfig();
        setProductConfig(config.app);

        // If a token is stored, attempt to fetch the current user.
        if (sessionStorage.getItem("insightiq_token")) {
          const response = await api("/auth/me");
          setUser(response.user);
          setModules(mergeModules(response.modules, config.modules));
          setMustChangePassword(response.user.must_change_password);
        }
      } catch {
        // On any error (e.g., invalid token), clear the stored token.
        sessionStorage.removeItem("insightiq_token");
      } finally {
        setLoading(false);
      }
    };
    restore();
  }, []);

  // Listen for global unauthorized events to reset auth state.
  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null);
      setModules([]);
      setMustChangePassword(false);
    };
    window.addEventListener("insightiq:unauthorized", handleUnauthorized);
    return () =>
      window.removeEventListener("insightiq:unauthorized", handleUnauthorized);
  }, []);

  /**
   * Authenticate a user with the given credentials.
   *
   * Performs a login request, stores the received access token, updates the
   * authentication state, and merges module information with the product config.
   *
   * @async
   * @param {string} username - The user's login name.
   * @param {string} password - The user's password.
   * @returns {Promise<object>} The full login response from the API.
   *
   * @throws {Error} Propagates any network or authentication errors.
   *
   * @example
   * const response = await login('alice', 'secret');
   * console.log(response.user);
   */
  const login = async (username, password) => {
    const [response, config] = await Promise.all([
      api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      }),
      loadProductConfig(),
    ]);

    // Persist the token for subsequent API calls.
    sessionStorage.setItem("insightiq_token", response.access_token);

    // Update context state with fresh data.
    setProductConfig(config.app);
    setUser(response.user);
    setModules(mergeModules(response.modules, config.modules));
    setMustChangePassword(response.must_change_password);
    return response;
  };

  /**
   * Log out the current user.
   *
   * Clears the stored token and resets all authentication related state.
   *
   * @example
   * logout();
   */
  const logout = () => {
    sessionStorage.removeItem("insightiq_token");
    setUser(null);
    setModules([]);
    setMustChangePassword(false);
  };

  // Memoize the context value to avoid unnecessary re‑renders.
  const value = useMemo(
    () => ({
      user,
      modules,
      productConfig,
      mustChangePassword,
      loading,
      login,
      logout,
      setMustChangePassword,
    }),
    [user, modules, productConfig, mustChangePassword, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Hook to access authentication context values.
 *
 * @returns {{
 *   user: object|null,
 *   modules: Array<object>,
 *   productConfig: {productName:string, productVersion:string},
 *   mustChangePassword: boolean,
 *   loading: boolean,
 *   login: function,
 *   logout: function,
 *   setMustChangePassword: function
 * }} The authentication context.
 *
 * @example
 * const { user, login, logout } = useAuth();
 */
export const useAuth = () => useContext(AuthContext);