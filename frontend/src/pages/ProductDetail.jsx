import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getProduct } from '../api/products';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';

export default function ProductDetail() {
  const { slug } = useParams();
  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [message, setMessage] = useState('');
  const { isAuthenticated } = useAuth();
  const { addItem } = useCart();
  const navigate = useNavigate();

  useEffect(() => {
    getProduct(slug).then(setProduct);
  }, [slug]);

  async function handleAddToCart() {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    await addItem(product.id, quantity);
    setMessage('Produto adicionado ao carrinho!');
  }

  if (!product) return <p>Carregando...</p>;

  return (
    <div className="product-detail">
      <div className="product-detail-images">
        {product.images.length > 0 ? (
          product.images.map((img) => <img key={img.id} src={img.image} alt={product.name} />)
        ) : (
          <div className="product-card-placeholder">Sem imagem</div>
        )}
      </div>
      <div className="product-detail-info">
        <span>{product.brand.name}</span>
        <h1>{product.name}{product.flavor ? ` - ${product.flavor}` : ''}</h1>
        <p className="product-detail-price">R$ {product.current_price}</p>
        <p>{product.description}</p>
        {product.weight_grams && <p>Peso: {product.weight_grams}g</p>}
        <p>{product.in_stock ? `${product.stock_quantity} em estoque` : 'Fora de estoque'}</p>

        <div className="add-to-cart">
          <input
            type="number"
            min="1"
            max={product.stock_quantity}
            value={quantity}
            onChange={(e) => setQuantity(Number(e.target.value))}
          />
          <button onClick={handleAddToCart} disabled={!product.in_stock}>
            Adicionar ao carrinho
          </button>
        </div>
        {message && <p className="success-message">{message}</p>}
      </div>
    </div>
  );
}
