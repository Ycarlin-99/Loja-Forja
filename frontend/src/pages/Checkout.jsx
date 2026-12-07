import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createAddress, createOrder, createPaymentPreference, listAddresses } from '../api/orders';
import { useCart } from '../context/CartContext';
import usePageTitle from '../hooks/usePageTitle';

const emptyAddress = {
  recipient_name: '', zip_code: '', street: '', number: '',
  complement: '', neighborhood: '', city: '', state: '',
};

export default function Checkout() {
  usePageTitle('Finalizar compra');
  const { cart, refreshCart } = useCart();
  const [addresses, setAddresses] = useState([]);
  const [selectedAddress, setSelectedAddress] = useState('');
  const [newAddress, setNewAddress] = useState(emptyAddress);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [placedOrder, setPlacedOrder] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    listAddresses().then((data) => {
      const items = data.results ?? data;
      setAddresses(items);
      if (items.length > 0) setSelectedAddress(items[0].id);
      else setShowForm(true);
    });
  }, []);

  async function handleSaveAddress(e) {
    e.preventDefault();
    const created = await createAddress(newAddress);
    setAddresses((prev) => [...prev, created]);
    setSelectedAddress(created.id);
    setShowForm(false);
  }

  async function goToPayment(orderId) {
    const preference = await createPaymentPreference(orderId);
    const url = preference.init_point || preference.sandbox_init_point;
    if (!url) throw new Error('Preferência de pagamento sem URL de redirecionamento.');
    window.location.href = url;
  }

  function paymentErrorMessage(err) {
    return err.response?.data?.detail
      || 'Não foi possível iniciar o pagamento agora. Seu pedido foi registrado e segue aguardando pagamento.';
  }

  async function handleCheckout() {
    setError('');
    if (!selectedAddress) {
      setError('Selecione um endereço de entrega.');
      return;
    }

    setSubmitting(true);
    let order;
    try {
      order = await createOrder(selectedAddress);
    } catch (err) {
      setError(err.response?.data?.detail || 'Não foi possível criar o pedido.');
      setSubmitting(false);
      return;
    }

    // Criar o pedido ja esvaziou o carrinho e baixou o estoque no servidor.
    // Sincronizar aqui, antes do pagamento, evita que a tela siga mostrando
    // itens que nao existem mais caso o passo seguinte falhe.
    setPlacedOrder(order);
    await refreshCart();

    try {
      await goToPayment(order.id);
    } catch (err) {
      setError(paymentErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRetryPayment() {
    setError('');
    setSubmitting(true);
    try {
      await goToPayment(placedOrder.id);
    } catch (err) {
      setError(paymentErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  // O pedido existe, so o pagamento nao foi concluido. Esta tela substitui o
  // aviso de "carrinho vazio", que esconderia o pedido recem-criado.
  if (placedOrder) {
    return (
      <div className="checkout">
        <h1>Pedido #{placedOrder.id} registrado</h1>
        <p>Total: R$ {placedOrder.total_amount}</p>
        <p>Status: aguardando pagamento.</p>
        {error && <p className="error-message">{error}</p>}
        <button onClick={handleRetryPayment} disabled={submitting} className="checkout-button">
          {submitting ? 'Processando...' : 'Tentar pagamento novamente'}
        </button>
        <button type="button" onClick={() => navigate('/')}>Voltar aos produtos</button>
      </div>
    );
  }

  if (!cart || cart.items.length === 0) {
    return <p>Seu carrinho está vazio. <button onClick={() => navigate('/')}>Voltar aos produtos</button></p>;
  }

  return (
    <div className="checkout">
      <h1>Finalizar compra</h1>

      <section>
        <h2>Endereço de entrega</h2>
        {addresses.map((addr) => (
          <label key={addr.id} className="address-option">
            <input
              type="radio"
              name="address"
              checked={String(selectedAddress) === String(addr.id)}
              onChange={() => setSelectedAddress(addr.id)}
            />
            {addr.street}, {addr.number} - {addr.city}/{addr.state}
          </label>
        ))}

        {!showForm && (
          <button type="button" onClick={() => setShowForm(true)}>Adicionar novo endereço</button>
        )}

        {showForm && (
          <form onSubmit={handleSaveAddress} className="address-form">
            <input placeholder="Nome do destinatário" required
              value={newAddress.recipient_name}
              onChange={(e) => setNewAddress({ ...newAddress, recipient_name: e.target.value })} />
            <input placeholder="CEP" required
              value={newAddress.zip_code}
              onChange={(e) => setNewAddress({ ...newAddress, zip_code: e.target.value })} />
            <input placeholder="Rua" required
              value={newAddress.street}
              onChange={(e) => setNewAddress({ ...newAddress, street: e.target.value })} />
            <input placeholder="Número" required
              value={newAddress.number}
              onChange={(e) => setNewAddress({ ...newAddress, number: e.target.value })} />
            <input placeholder="Complemento"
              value={newAddress.complement}
              onChange={(e) => setNewAddress({ ...newAddress, complement: e.target.value })} />
            <input placeholder="Bairro" required
              value={newAddress.neighborhood}
              onChange={(e) => setNewAddress({ ...newAddress, neighborhood: e.target.value })} />
            <input placeholder="Cidade" required
              value={newAddress.city}
              onChange={(e) => setNewAddress({ ...newAddress, city: e.target.value })} />
            <input placeholder="UF" maxLength={2} required
              value={newAddress.state}
              onChange={(e) => setNewAddress({ ...newAddress, state: e.target.value.toUpperCase() })} />
            <button type="submit">Salvar endereço</button>
          </form>
        )}
      </section>

      <section>
        <h2>Resumo</h2>
        <p>Total: R$ {cart.total}</p>
      </section>

      {error && <p className="error-message">{error}</p>}
      <button onClick={handleCheckout} disabled={submitting} className="checkout-button">
        {submitting ? 'Processando...' : 'Pagar com Mercado Pago'}
      </button>
    </div>
  );
}
