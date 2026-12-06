import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { AuthProvider } from './context/AuthContext';
import { CartProvider } from './context/CartContext';
import Cart from './pages/Cart';
import Checkout from './pages/Checkout';
import CheckoutStatus from './pages/CheckoutStatus';
import Login from './pages/Login';
import Orders from './pages/Orders';
import ProductDetail from './pages/ProductDetail';
import ProductList from './pages/ProductList';
import Register from './pages/Register';
import './App.css';

function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<ProductList />} />
            <Route path="produtos/:slug" element={<ProductDetail />} />
            <Route path="carrinho" element={<Cart />} />
            <Route path="pedidos" element={<Orders />} />
            <Route path="checkout" element={<Checkout />} />
            <Route path="checkout/sucesso" element={<CheckoutStatus status="sucesso" />} />
            <Route path="checkout/pendente" element={<CheckoutStatus status="pendente" />} />
            <Route path="checkout/erro" element={<CheckoutStatus status="erro" />} />
            <Route path="login" element={<Login />} />
            <Route path="registro" element={<Register />} />
          </Route>
        </Routes>
      </CartProvider>
    </AuthProvider>
  );
}

export default App;
