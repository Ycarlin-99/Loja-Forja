import apiClient from './client';

export async function listProducts(params = {}) {
  const { data } = await apiClient.get('/products/', { params });
  return data;
}

export async function getProduct(slug) {
  const { data } = await apiClient.get(`/products/${slug}/`);
  return data;
}

export async function listCategories() {
  const { data } = await apiClient.get('/categories/');
  return data;
}

export async function listBrands() {
  const { data } = await apiClient.get('/brands/');
  return data;
}
