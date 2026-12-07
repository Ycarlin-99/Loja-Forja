import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import Avaliacoes from '../components/Avaliacoes';
import Estrelas from '../components/Estrelas';
import ProductCard from '../components/ProductCard';
import { getProduct, listRelated } from '../api/products';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import usePageTitle from '../hooks/usePageTitle';

export default function ProductDetail() {
  const { slug } = useParams();
  const [product, setProduct] = useState(null);
  const [relacionados, setRelacionados] = useState([]);
  const [variantId, setVariantId] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [aba, setAba] = useState('uso');
  const [message, setMessage] = useState('');
  const [erro, setErro] = useState('');
  const { isAuthenticated } = useAuth();
  const { addItem } = useCart();
  const navigate = useNavigate();

  useEffect(() => {
    setProduct(null);
    setRelacionados([]);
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
    // Lista separada: se os relacionados falharem, a página do produto ainda
    // carrega. É um complemento, não parte da compra.
    listRelated(slug).then(setRelacionados).catch(() => setRelacionados([]));
  }, [slug]);

  const variant = useMemo(
    () => product?.variants.find((v) => v.id === variantId) ?? null,
    [product, variantId]
  );

  usePageTitle(
    product ? `${product.name} — ${product.brand.name}` : null,
    product?.description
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

        {product.review_count > 0 && (
          <Estrelas nota={product.rating_average} total={product.review_count} />
        )}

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
            {/* Rende quantas doses: ajuda a comparar tamanhos, porque o pote
                maior quase nunca custa o dobro do menor. */}
            {variant.servings && ` · rende ${variant.servings} doses`}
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

      <FichaDoProduto produto={product} abaAtiva={aba} aoTrocarAba={setAba} />

      <Avaliacoes
        slug={product.slug}
        media={product.rating_average}
        total={product.review_count}
      />

      {relacionados.length > 0 && (
        <section className="relacionados">
          <h2>Quem viu este, viu também</h2>
          <div className="product-grid">
            {relacionados.map((item) => (
              <ProductCard key={item.id} product={item} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

// Só entram as abas que têm conteúdo: um produto sem tabela nutricional
// cadastrada não deve mostrar uma aba vazia.
function abasDisponiveis(produto) {
  const abas = [];
  if (produto.usage_instructions) abas.push({ id: 'uso', titulo: 'Modo de uso' });
  if (produto.nutrition_facts?.length) {
    abas.push({ id: 'tabela', titulo: 'Tabela nutricional' });
  }
  if (produto.ingredients) abas.push({ id: 'ingredientes', titulo: 'Ingredientes' });
  if (produto.warnings) abas.push({ id: 'avisos', titulo: 'Advertências' });
  return abas;
}

function FichaDoProduto({ produto, abaAtiva, aoTrocarAba }) {
  const abas = abasDisponiveis(produto);
  if (!abas.length) return null;

  // Se a aba guardada no estado não existe neste produto, cai na primeira.
  const atual = abas.some((a) => a.id === abaAtiva) ? abaAtiva : abas[0].id;

  return (
    <section className="ficha">
      <div className="ficha-abas" role="tablist" aria-label="Informações do produto">
        {abas.map((a) => (
          <button
            key={a.id}
            type="button"
            role="tab"
            id={`aba-${a.id}`}
            aria-selected={a.id === atual}
            aria-controls={`painel-${a.id}`}
            className={`ficha-aba ${a.id === atual ? 'ficha-aba-ativa' : ''}`}
            onClick={() => aoTrocarAba(a.id)}
          >
            {a.titulo}
          </button>
        ))}
      </div>

      <div
        className="ficha-painel"
        role="tabpanel"
        id={`painel-${atual}`}
        aria-labelledby={`aba-${atual}`}
      >
        {atual === 'uso' && <p>{produto.usage_instructions}</p>}
        {atual === 'ingredientes' && <p>{produto.ingredients}</p>}
        {atual === 'avisos' && <p>{produto.warnings}</p>}

        {atual === 'tabela' && (
          <>
            {produto.serving_size && (
              <p className="ficha-porcao">
                Porção: <strong>{produto.serving_size}</strong>
              </p>
            )}
            <table className="tabela-nutricional">
              <thead>
                <tr>
                  <th scope="col">Nutriente</th>
                  <th scope="col">Quantidade por porção</th>
                  <th scope="col">%VD</th>
                </tr>
              </thead>
              <tbody>
                {produto.nutrition_facts.map((linha) => (
                  <tr key={linha.id}>
                    <td>{linha.name}</td>
                    <td>{linha.amount}</td>
                    <td>{linha.daily_value || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="ficha-nota">
              %VD = percentual de valores diários com base em uma dieta de 2.000 kcal.
              ** Valor diário não estabelecido. Confira sempre o rótulo do produto.
            </p>
          </>
        )}
      </div>
    </section>
  );
}
