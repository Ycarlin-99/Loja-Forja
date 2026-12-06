import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext';

export default function Cart() {
  const { cart, loading, updateItem, removeItem } = useCart();

  if (loading) return <p>Carregando carrinho...</p>;

  if (!cart || cart.items.length === 0) {
    return (
      <div>
        <h1>Carrinho</h1>
        <p>Seu carrinho está vazio.</p>
        <Link to="/">Ver produtos</Link>
      </div>
    );
  }

  return (
    <div>
      <h1>Carrinho</h1>
      <table className="cart-table">
        <thead>
          <tr>
            <th>Produto</th>
            <th>Quantidade</th>
            <th>Subtotal</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {cart.items.map((item) => (
            <tr key={item.id}>
              <td>
                <Link to={`/produtos/${item.variant.product_slug}`}>
                  {item.variant.product_name}
                </Link>
                {item.variant.label !== 'Padrão' && (
                  <span className="cart-variacao">{item.variant.label}</span>
                )}
              </td>
              <td>
                <input
                  type="number"
                  min="1"
                  max={item.variant.stock_quantity}
                  value={item.quantity}
                  onChange={(e) => updateItem(item.id, Number(e.target.value))}
                />
              </td>
              <td>R$ {item.subtotal}</td>
              <td>
                <button onClick={() => removeItem(item.id)}>Remover</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="cart-total">Total: R$ {cart.total}</p>
      <Link to="/checkout" className="checkout-button">Finalizar compra</Link>
    </div>
  );
}
