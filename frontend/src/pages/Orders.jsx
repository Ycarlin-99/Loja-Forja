import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { cancelOrder, createPaymentPreference, listOrders } from '../api/orders';
import usePageTitle from '../hooks/usePageTitle';

// Cada situação ganha uma cor própria: numa lista de pedidos, o status é a
// primeira coisa que a pessoa procura.
const CLASSE_STATUS = {
  pending: 'status-pendente',
  paid: 'status-pago',
  processing: 'status-processando',
  shipped: 'status-enviado',
  delivered: 'status-entregue',
  cancelled: 'status-cancelado',
};

function formatarData(iso) {
  return new Date(iso).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function Orders() {
  const [pedidos, setPedidos] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [ocupado, setOcupado] = useState(null);
  usePageTitle('Meus pedidos');

  useEffect(() => {
    listOrders()
      .then((dados) => setPedidos(dados.results ?? dados))
      .catch(() => setErro('Não consegui carregar seus pedidos. Tente recarregar a página.'))
      .finally(() => setCarregando(false));
  }, []);

  async function handleCancelar(pedido) {
    const certeza = window.confirm(
      `Cancelar o pedido #${pedido.id}? Os itens voltam para o estoque e esta ação não pode ser desfeita.`
    );
    if (!certeza) return;

    setOcupado(pedido.id);
    setErro('');
    try {
      const atualizado = await cancelOrder(pedido.id);
      setPedidos((atuais) => atuais.map((p) => (p.id === atualizado.id ? atualizado : p)));
    } catch (falha) {
      setErro(
        falha.response?.data?.detail ?? 'Não consegui cancelar o pedido. Tente de novo.'
      );
    } finally {
      setOcupado(null);
    }
  }

  async function handlePagar(pedido) {
    setOcupado(pedido.id);
    setErro('');
    try {
      const preferencia = await createPaymentPreference(pedido.id);
      const url = preferencia.init_point || preferencia.sandbox_init_point;
      if (!url) throw new Error('sem url');
      window.location.href = url;
    } catch (falha) {
      setErro(
        falha.response?.data?.detail ??
          'Não consegui abrir o pagamento agora. Tente novamente em instantes.'
      );
      setOcupado(null);
    }
  }

  if (carregando) return <p>Carregando seus pedidos...</p>;

  if (!pedidos.length) {
    return (
      <div>
        <h1>Meus pedidos</h1>
        {erro ? (
          <p className="error-message">{erro}</p>
        ) : (
          <p>Você ainda não fez nenhum pedido.</p>
        )}
        <Link to="/">Ver produtos</Link>
      </div>
    );
  }

  return (
    <div>
      <h1>Meus pedidos</h1>
      {erro && <p className="error-message">{erro}</p>}

      <div className="pedidos">
        {pedidos.map((pedido) => (
          <article key={pedido.id} className="pedido">
            <header className="pedido-topo">
              <div>
                <strong>Pedido #{pedido.id}</strong>
                <span className="pedido-data">{formatarData(pedido.created_at)}</span>
              </div>
              <span className={`pedido-status ${CLASSE_STATUS[pedido.status] ?? ''}`}>
                {pedido.status_label}
              </span>
            </header>

            <ul className="pedido-itens">
              {pedido.items.map((item) => (
                <li key={item.id}>
                  <span>
                    {item.quantity}x {item.product_name}
                    {item.variant_label && item.variant_label !== 'Padrão' && (
                      <em> · {item.variant_label}</em>
                    )}
                  </span>
                  <span>R$ {item.subtotal}</span>
                </li>
              ))}
            </ul>

            <dl className="pedido-valores">
              <div>
                <dt>Produtos</dt>
                <dd>R$ {pedido.items_amount}</dd>
              </div>
              <div>
                <dt>Frete</dt>
                <dd>
                  {Number(pedido.shipping_cost) === 0 ? 'Grátis' : `R$ ${pedido.shipping_cost}`}
                </dd>
              </div>
              <div className="pedido-total">
                <dt>Total</dt>
                <dd>R$ {pedido.total_amount}</dd>
              </div>
            </dl>

            {pedido.endereco && (
              <p className="pedido-endereco">
                <strong>{pedido.destinatario}</strong>
                <br />
                {pedido.endereco}
              </p>
            )}

            {pedido.pode_cancelar && (
              <div className="pedido-acoes">
                <button
                  type="button"
                  className="checkout-button"
                  onClick={() => handlePagar(pedido)}
                  disabled={ocupado === pedido.id}
                >
                  Pagar agora
                </button>
                <button
                  type="button"
                  className="botao-cancelar"
                  onClick={() => handleCancelar(pedido)}
                  disabled={ocupado === pedido.id}
                >
                  Cancelar pedido
                </button>
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
