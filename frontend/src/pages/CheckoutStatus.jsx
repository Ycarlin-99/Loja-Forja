import { Link } from 'react-router-dom';

const MESSAGES = {
  sucesso: { title: 'Pagamento aprovado!', text: 'Obrigado pela compra. Você pode acompanhar o status na sua conta.' },
  pendente: { title: 'Pagamento pendente', text: 'Assim que a confirmação chegar, atualizaremos seu pedido.' },
  erro: { title: 'Pagamento não concluído', text: 'Algo deu errado ao processar o pagamento. Tente novamente.' },
};

export default function CheckoutStatus({ status }) {
  const { title, text } = MESSAGES[status];
  return (
    <div className="checkout-status">
      <h1>{title}</h1>
      <p>{text}</p>
      <Link to="/">Voltar aos produtos</Link>
    </div>
  );
}
