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
              <td>{item.product.name}{item.product.flavor ? ` - ${item.product.flavor}` : ''}</td>
              <td>
                <input
                  type="number"
                  min="1"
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
