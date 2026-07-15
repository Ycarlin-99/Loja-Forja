import { Link } from 'react-router-dom';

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
        <h3>{product.name}{product.flavor ? ` - ${product.flavor}` : ''}</h3>
        <p className="product-card-price">R$ {product.current_price}</p>
        {!product.in_stock && <span className="badge-out">Fora de estoque</span>}
      </div>
    </Link>
  );
}
