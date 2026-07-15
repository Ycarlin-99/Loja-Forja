import apiClient from './client';

export async function register(payload) {
  const { data } = await apiClient.post('/auth/register/', payload);
  return data;
}

export async function login(username, password) {
  const { data } = await apiClient.post('/auth/login/', { username, password });
  return data;
}
