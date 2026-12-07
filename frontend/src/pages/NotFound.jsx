import { Link } from 'react-router-dom';
import usePageTitle from '../hooks/usePageTitle';

export default function NotFound() {
  usePageTitle('Página não encontrada');

  return (
    <div className="erro-fatal">
      <h1>Página não encontrada</h1>
      <p>O endereço que você abriu não existe ou foi movido.</p>
      <div className="erro-fatal-acoes">
        <Link to="/" className="checkout-button">
          Ver produtos
        </Link>
      </div>
    </div>
  );
}
