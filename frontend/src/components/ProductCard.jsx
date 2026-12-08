import { Link } from 'react-router-dom';
import Estrelas from './Estrelas';
import Preco from './Preco';

export default function ProductCard({ product }) {
  return (
    <Link to={`/produtos/${product.slug}`} className="product-card">
      <div className="product-card-image">
        {/* Os selos ficam sobre a foto, onde o olho passa primeiro. Desconto
            na frente dos outros: é o que muda a decisão. */}
        <div className="product-card-selos">
          {product.discount_percent > 0 && (
            <span className="selo selo-desconto">-{product.discount_percent}%</span>
          )}
          {product.is_new && <span className="selo selo-novo">Lançamento</span>}
          {product.in_stock && product.low_stock && (
            <span className="selo selo-ultimas">Últimas unidades</span>
          )}
        </div>
        {product.primary_image ? (
          <img src={product.primary_image} alt={product.name} />
        ) : (
          <div className="product-card-placeholder">Sem imagem</div>
        )}
      </div>
      <div className="product-card-body">
        <span className="product-card-brand">{product.brand}</span>
        <h3>{product.name}</h3>
        {product.review_count > 0 && (
          <Estrelas
            nota={product.rating_average}
            total={product.review_count}
            tamanho="pequena"
          />
        )}
        {/* Com variações de preços diferentes, o card mostra o menor com
            "a partir de" — anunciar um preço só seria enganoso. */}
        {product.has_price_range && <span className="product-card-desde">a partir de</span>}
        <Preco
          // Sem o bloco pronto do servidor, mostra ao menos o valor cobrado:
          // uma API mais antiga não deve apagar o preço da vitrine.
          preco={product.preco ?? { total: product.current_price }}
          precoCheio={product.list_price}
          tamanho="card"
        />
        {product.variant_count > 1 && (
          <span className="product-card-opcoes">
            {product.variant_count} opções
          </span>
        )}
        {!product.in_stock && <span className="badge-out">Fora de estoque</span>}
      </div>
    </Link>
  );
}
