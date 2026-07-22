import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listOrders } from '../api/orders';
import { useAuth } from '../context/AuthContext';

const STATUS_LABELS = {
  pending: 'Pedido recebido',
  paid: 'Pago',
  processing: 'Em separação',
  shipped: 'Enviado',
  delivered: 'Entregue',
  cancelled: 'Cancelado',
};

export default function Orders() {
  const { isAuthenticated } = useAuth();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      setLoading(false);
      return;
    }
    listOrders()
      .then((data) => setOrders(data.results ?? data))
      .finally(() => setLoading(false));
  }, [isAuthenticated]);

  if (!isAuthenticated) {
    return (
      <div>
        <h1>Meus pedidos</h1>
        <p>Você precisa <Link to="/login">entrar</Link> para ver seus pedidos.</p>
      </div>
    );
  }

  if (loading) return <p>Carregando pedidos...</p>;

  if (orders.length === 0) {
    return (
      <div>
        <h1>Meus pedidos</h1>
        <p>Você ainda não fez nenhum pedido.</p>
        <Link to="/">Ver produtos</Link>
      </div>
    );
  }

  return (
    <div>
      <h1>Meus pedidos</h1>
      <div className="orders-list">
        {orders.map((order) => (
          <div key={order.id} className="order-card">
            <div className="order-card-header">
              <span>Pedido <strong>#{order.id}</strong></span>
              <span className={`order-status order-status-${order.status}`}>
                {STATUS_LABELS[order.status] ?? order.status}
              </span>
            </div>
            <ul className="order-items">
              {order.items.map((item) => (
                <li key={item.id}>
                  {item.quantity}x {item.product.name}
                  {item.product.flavor ? ` - ${item.product.flavor}` : ''}
                </li>
              ))}
            </ul>
            <p className="order-total">Total: R$ {order.total_amount}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
