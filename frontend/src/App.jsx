import { Route, Routes } from 'react-router-dom';
import ErrorBoundary from './components/ErrorBoundary';
import Layout from './components/Layout';
import { AuthProvider } from './context/AuthContext';
import { CartProvider } from './context/CartContext';
import Cart from './pages/Cart';
import Checkout from './pages/Checkout';
import CheckoutStatus from './pages/CheckoutStatus';
import Login from './pages/Login';
import NotFound from './pages/NotFound';
import Orders from './pages/Orders';
import ProductDetail from './pages/ProductDetail';
import ProductList from './pages/ProductList';
import Register from './pages/Register';
import './App.css';

function App() {
  return (
    // Fora dos provedores: se o contexto de autenticação ou de carrinho
    // quebrar na montagem, ainda assim o visitante vê uma mensagem.
    <ErrorBoundary>
      <AuthProvider>
        <CartProvider>
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<ProductList />} />
              {/* URL própria por categoria, compartilhável e indexável.
                  A vitrine é a mesma; só o filtro vem da rota. */}
              <Route path="categoria/:slug" element={<ProductList />} />
              <Route path="marca/:slug" element={<ProductList />} />
              <Route path="produtos/:slug" element={<ProductDetail />} />
              <Route path="carrinho" element={<Cart />} />
              <Route path="pedidos" element={<Orders />} />
              <Route path="checkout" element={<Checkout />} />
              <Route path="checkout/sucesso" element={<CheckoutStatus status="sucesso" />} />
              <Route path="checkout/pendente" element={<CheckoutStatus status="pendente" />} />
              <Route path="checkout/erro" element={<CheckoutStatus status="erro" />} />
              <Route path="login" element={<Login />} />
              <Route path="registro" element={<Register />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </CartProvider>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
