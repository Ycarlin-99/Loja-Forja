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

// Sabores em uso no catálogo, para o filtro da vitrine.
export async function listFlavors() {
  const { data } = await apiClient.get('/flavors/');
  return data;
}

// Produtos parecidos, para o fim da página de produto.
export async function listRelated(slug) {
  const { data } = await apiClient.get(`/products/${slug}/relacionados/`);
  return data;
}

export async function listReviews(slug) {
  const { data } = await apiClient.get(`/products/${slug}/avaliacoes/`);
  return data;
}

export async function createReview(slug, payload) {
  const { data } = await apiClient.post(`/products/${slug}/avaliacoes/`, payload);
  return data;
}

// Só as perguntas que a loja já respondeu: é o que a API devolve.
export async function listQuestions(slug) {
  const { data } = await apiClient.get(`/products/${slug}/perguntas/`);
  return data;
}

export async function createQuestion(slug, question) {
  const { data } = await apiClient.post(`/products/${slug}/perguntas/`, { question });
  return data;
}
