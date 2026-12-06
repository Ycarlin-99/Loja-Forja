import apiClient from './client';

export async function getCart() {
  const { data } = await apiClient.get('/cart/');
  return data;
}

// O carrinho guarda a variação (sabor/tamanho), não o produto: é a variação
// que tem preço e estoque próprios.
export async function addCartItem(variantId, quantity = 1) {
  const { data } = await apiClient.post('/cart/items/', { variant_id: variantId, quantity });
  return data;
}

export async function updateCartItem(itemId, quantity) {
  const { data } = await apiClient.patch(`/cart/items/${itemId}/`, { quantity });
  return data;
}

export async function removeCartItem(itemId) {
  const { data } = await apiClient.delete(`/cart/items/${itemId}/`);
  return data;
}
