import { Link } from 'react-router-dom';
import Estrelas from './Estrelas';

export default function ProductCard({ product }) {
  return (
    <Link to={`/produtos/${product.slug}`} className="product-card">
      <div className="product-card-image">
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
        <p className="product-card-price">
          {/* Com variações de preços diferentes, o card mostra o menor com
              "a partir de" — anunciar um preço só seria enganoso. */}
          {product.has_price_range && <span className="product-card-desde">a partir de</span>}
          R$ {product.current_price}
          {/* Sem o preco antigo riscado, a promocao vira so um preco menor e
              a pessoa nao percebe que esta levando desconto. */}
          {product.list_price && (
            <span className="product-card-price-old">R$ {product.list_price}</span>
          )}
        </p>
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
