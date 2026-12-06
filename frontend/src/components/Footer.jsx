import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listBrands, listCategories } from '../api/products';
import { useAuth } from '../context/AuthContext';
import Logo from './Logo';

export default function Footer() {
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const { isAuthenticated } = useAuth();

  // Categorias e marcas vem da API em vez de uma lista fixa: conforme o
  // catalogo cresce, os atalhos do rodape acompanham sem precisar de edicao.
  // Se a API estiver fora, as colunas somem em vez de quebrar o rodape inteiro.
  useEffect(() => {
    listCategories().then((data) => setCategories(data.results ?? data)).catch(() => setCategories([]));
    listBrands().then((data) => setBrands(data.results ?? data)).catch(() => setBrands([]));
  }, []);

  return (
    <footer className="site-footer">
      <div className="footer-cols">
        <div className="footer-brand">
          <Link to="/" className="footer-logo">
            <Logo />
            <span className="logo-word"><span>Loja</span> Forja</span>
          </Link>
          <p>
            Proteínas, creatinas, pré-treinos e vitaminas das marcas que levam a sério
            quem treina.
          </p>
          <p className="footer-pay">Pagamento processado pelo Mercado Pago.</p>
        </div>

        <nav className="footer-col" aria-labelledby="rodape-navegacao">
          <h2 id="rodape-navegacao">Navegação</h2>
          <Link to="/">Todos os produtos</Link>
          <Link to="/carrinho">Carrinho</Link>
          {isAuthenticated ? (
            <>
              <Link to="/pedidos">Meus pedidos</Link>
              <Link to="/checkout">Finalizar compra</Link>
            </>
          ) : (
            <>
              <Link to="/login">Entrar</Link>
              <Link to="/registro">Criar conta</Link>
            </>
          )}
        </nav>

        {categories.length > 0 && (
          <nav className="footer-col" aria-labelledby="rodape-categorias">
            <h2 id="rodape-categorias">Categorias</h2>
            {categories.map((cat) => (
              <Link key={cat.id} to={`/?category=${cat.slug}`}>{cat.name}</Link>
            ))}
          </nav>
        )}

        {brands.length > 0 && (
          <nav className="footer-col" aria-labelledby="rodape-marcas">
            <h2 id="rodape-marcas">Marcas</h2>
            {brands.map((brand) => (
              <Link key={brand.id} to={`/?brand=${brand.slug}`}>{brand.name}</Link>
            ))}
          </nav>
        )}
      </div>

      <div className="footer-base">
        <p>© {new Date().getFullYear()} Loja Forja</p>
        <p>Todos os direitos reservados.</p>
      </div>
    </footer>
  );
}
