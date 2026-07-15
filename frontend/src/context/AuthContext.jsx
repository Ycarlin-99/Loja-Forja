import { createContext, useContext, useState } from 'react';
import { login as loginRequest, register as registerRequest } from '../api/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(localStorage.getItem('authToken'));

  async function login(username, password) {
    const data = await loginRequest(username, password);
    localStorage.setItem('authToken', data.token);
    setToken(data.token);
  }

  async function register(payload) {
    await registerRequest(payload);
    await login(payload.username, payload.password);
  }

  function logout() {
    localStorage.removeItem('authToken');
    setToken(null);
  }

  return (
    <AuthContext.Provider value={{ token, isAuthenticated: !!token, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
