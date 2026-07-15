import apiClient from './client';

export async function getCart() {
  const { data } = await apiClient.get('/cart/');
  return data;
}

export async function addCartItem(productId, quantity = 1) {
  const { data } = await apiClient.post('/cart/items/', { product_id: productId, quantity });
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
