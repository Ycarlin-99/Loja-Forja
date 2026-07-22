import { Link, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';

export default function Layout() {
  const { isAuthenticated, logout } = useAuth();
  const { itemCount } = useCart();

  return (
    <div className="app-shell">
      <header className="site-header">
        <Link to="/" className="logo">Loja Forja</Link>
        <nav>
          <Link to="/">Produtos</Link>
          <Link to="/carrinho">Carrinho ({itemCount})</Link>
          {isAuthenticated ? (
            <>
              <Link to="/meus-pedidos">Meus pedidos</Link>
              <button onClick={logout}>Sair</button>
            </>
          ) : (
            <Link to="/login">Entrar</Link>
          )}
        </nav>
      </header>
      <main className="site-main">
        <Outlet />
      </main>
    </div>
  );
}
