import { Link, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import BarraFreteGratis from './BarraFreteGratis';
import ChatWidget from './ChatWidget';
import Footer from './Footer';
import Logo from './Logo';

export default function Layout() {
  const { isAuthenticated, logout } = useAuth();
  const { itemCount } = useCart();

  return (
    <div className="app-shell">
      <header className="site-header">
        <Link to="/" className="logo" aria-label="Loja Forja — página inicial">
          <Logo />
          <span className="logo-word"><span>Loja</span> Forja</span>
        </Link>
        <nav>
          <Link to="/">Produtos</Link>
          <Link to="/carrinho">Carrinho ({itemCount})</Link>
          {isAuthenticated ? (
            <>
              <Link to="/pedidos">Meus pedidos</Link>
              <button onClick={logout}>Sair</button>
            </>
          ) : (
            <Link to="/login">Entrar</Link>
          )}
        </nav>
      </header>
      <BarraFreteGratis />
      <main className="site-main">
        <Outlet />
      </main>
      <Footer />
      <ChatWidget />
    </div>
  );
}
