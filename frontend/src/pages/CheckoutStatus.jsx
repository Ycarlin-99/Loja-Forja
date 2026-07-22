import { Link, useLocation } from 'react-router-dom';

export default function CheckoutStatus() {
  const { state } = useLocation();
  const orderId = state?.orderId;

  return (
    <div className="checkout-status">
      <h1>Pedido recebido!</h1>
      {orderId && <p className="order-number">Seu pedido é o <strong>#{orderId}</strong>.</p>}
      <p>Obrigado pela compra. Em breve entraremos em contato para combinar o pagamento e a entrega.</p>
      <div className="checkout-status-actions">
        <Link to="/meus-pedidos" className="checkout-button">Ver meus pedidos</Link>
        <Link to="/">Voltar aos produtos</Link>
      </div>
    </div>
  );
}
