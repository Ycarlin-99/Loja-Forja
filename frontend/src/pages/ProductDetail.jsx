import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getProduct } from '../api/products';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';

export default function ProductDetail() {
  const { slug } = useParams();
  const [product, setProduct] = useState(null);
  const [variantId, setVariantId] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [message, setMessage] = useState('');
  const [erro, setErro] = useState('');
  const { isAuthenticated } = useAuth();
  const { addItem } = useCart();
  const navigate = useNavigate();

  useEffect(() => {
    setProduct(null);
    setVariantId(null);
    setMessage('');
    setErro('');
    getProduct(slug).then((dados) => {
      setProduct(dados);
      // Começa na primeira variação com estoque; se todas estiverem esgotadas,
      // na primeira mesmo, para a página não abrir sem nada selecionado.
      const disponivel = dados.variants.find((v) => v.in_stock) ?? dados.variants[0];
      setVariantId(disponivel?.id ?? null);
    });
  }, [slug]);

  const variant = useMemo(
    () => product?.variants.find((v) => v.id === variantId) ?? null,
    [product, variantId]
  );

  function escolherVariacao(id) {
    setVariantId(id);
    setQuantity(1);
    setMessage('');
    setErro('');
  }

  async function handleAddToCart() {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    if (!variant) return;
    setMessage('');
    setErro('');
    try {
      await addItem(variant.id, quantity);
      setMessage('Produto adicionado ao carrinho!');
    } catch {
      setErro('Não consegui adicionar ao carrinho. Tente de novo.');
    }
  }

  if (!product) return <p>Carregando...</p>;

  // A foto acompanha o sabor escolhido; sem foto da variação, cai na do produto.
  const imagens = variant?.image
    ? [{ id: `v-${variant.id}`, image: variant.image }]
    : product.images;

  const temVariasOpcoes = product.variants.length > 1;

  return (
    <div className="product-detail">
      <div className="product-detail-images">
        {imagens.length > 0 ? (
          imagens.map((img) => <img key={img.id} src={img.image} alt={product.name} />)
        ) : (
          <div className="product-card-placeholder">Sem imagem</div>
        )}
      </div>

      <div className="product-detail-info">
        <span>{product.brand.name}</span>
        <h1>{product.name}</h1>

        {variant ? (
          <p className="product-detail-price">
            R$ {variant.current_price}
            {variant.is_on_sale && (
              <span className="product-detail-price-old">R$ {variant.price}</span>
            )}
          </p>
        ) : (
          <p className="product-detail-price">Indisponível</p>
        )}

        <p>{product.description}</p>

        {temVariasOpcoes && (
          <div className="variacoes">
            <h2>Escolha a opção</h2>
            <div className="variacoes-lista" role="group" aria-label="Opções do produto">
              {product.variants.map((opcao) => (
                <button
                  key={opcao.id}
                  type="button"
                  className={`variacao ${opcao.id === variantId ? 'variacao-ativa' : ''} ${
                    opcao.in_stock ? '' : 'variacao-esgotada'
                  }`}
                  onClick={() => escolherVariacao(opcao.id)}
                  aria-pressed={opcao.id === variantId}
                >
                  <strong>{opcao.label}</strong>
                  <span>R$ {opcao.current_price}</span>
                  {!opcao.in_stock && <small>esgotado</small>}
                </button>
              ))}
            </div>
          </div>
        )}

        {variant && (
          <p className="estoque-info">
            {variant.in_stock
              ? `${variant.stock_quantity} em estoque`
              : temVariasOpcoes
                ? 'Esta opção está esgotada'
                : 'Fora de estoque'}
          </p>
        )}

        <div className="add-to-cart">
          <input
            type="number"
            min="1"
            max={variant?.stock_quantity ?? 1}
            value={quantity}
            onChange={(e) => setQuantity(Number(e.target.value))}
            aria-label="Quantidade"
          />
          <button onClick={handleAddToCart} disabled={!variant?.in_stock}>
            Adicionar ao carrinho
          </button>
        </div>

        {message && <p className="success-message">{message}</p>}
        {erro && <p className="error-message">{erro}</p>}
      </div>
    </div>
  );
}
