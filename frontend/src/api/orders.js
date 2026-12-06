import apiClient from './client';

export async function listAddresses() {
  const { data } = await apiClient.get('/addresses/');
  return data;
}

export async function createAddress(payload) {
  const { data } = await apiClient.post('/addresses/', payload);
  return data;
}

export async function createOrder(addressId) {
  const { data } = await apiClient.post('/orders/', { address_id: addressId });
  return data;
}

export async function listOrders() {
  const { data } = await apiClient.get('/orders/');
  return data;
}

// Cancelar devolve o estoque reservado pelo pedido.
export async function cancelOrder(orderId) {
  const { data } = await apiClient.post(`/orders/${orderId}/cancelar/`);
  return data;
}

export async function createPaymentPreference(orderId) {
  const { data } = await apiClient.post(`/payments/orders/${orderId}/preference/`);
  return data;
}
