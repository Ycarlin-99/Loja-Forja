import { Link } from 'react-router-dom';
import { formatarReal } from '../components/Preco';
import { useCart } from '../context/CartContext';
import usePageTitle from '../hooks/usePageTitle';

export default function Cart() {
  const { cart, loading, updateItem, removeItem } = useCart();
  usePageTitle('Carrinho');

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
              <td>{formatarReal(item.subtotal)}</td>
              <td>
                <button onClick={() => removeItem(item.id)}>Remover</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <dl className="cart-resumo">
        <div>
          <dt>Produtos</dt>
          <dd>{formatarReal(cart.items_total)}</dd>
        </div>
        <div>
          <dt>Frete</dt>
          <dd>
            {Number(cart.shipping_cost) === 0
              ? 'Grátis'
              : formatarReal(cart.shipping_cost)}
          </dd>
        </div>
        <div className="cart-total">
          <dt>Total</dt>
          <dd>{formatarReal(cart.total)}</dd>
        </div>
        {/* Preço à vista e parcelamento também no fechamento: quem viu
            "10% no Pix" na página do produto espera o mesmo desconto aqui. */}
        {cart.preco?.a_vista && (
          <div className="cart-a-vista">
            <dt>No Pix ou boleto</dt>
            <dd>
              {formatarReal(cart.preco.a_vista)}
              <small>
                {cart.preco.desconto_a_vista_percentual}% de desconto
              </small>
            </dd>
          </div>
        )}
        {cart.preco?.parcelamento && (
          <div className="cart-parcelado">
            <dt>Parcelado</dt>
            <dd>
              {cart.preco.parcelamento.vezes}x de{' '}
              {formatarReal(cart.preco.parcelamento.valor)} sem juros
            </dd>
          </div>
        )}
      </dl>

      {cart.falta_para_frete_gratis && (
        <p className="cart-frete-aviso">
          Faltam {formatarReal(cart.falta_para_frete_gratis)} para o frete sair
          de graça.
        </p>
      )}

      <Link to="/checkout" className="checkout-button">Finalizar compra</Link>
    </div>
  );
}
