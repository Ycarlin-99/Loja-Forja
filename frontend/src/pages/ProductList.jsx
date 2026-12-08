import { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import Paginacao from '../components/Paginacao';
import ProductCard from '../components/ProductCard';
import { listBrands, listCategories, listFlavors, listProducts } from '../api/products';
import usePageTitle from '../hooks/usePageTitle';

// Campos que viajam na query string. Categoria e marca ficam de fora porque
// podem virar caminho (/categoria/creatinas) — são tratados à parte.
const CAMPOS_QUERY = ['search', 'ordering', 'in_stock', 'flavor'];

/**
 * Monta a URL da vitrine a partir dos filtros.
 *
 * Quando só a categoria (ou só a marca) está ativa, a URL vira caminho:
 * /categoria/creatinas, que é compartilhável e indexável. Com as duas juntas
 * não há caminho possível, então ambas voltam para a query string.
 */
function montarUrl(filtros) {
  const { category, brand, ...resto } = filtros;
  const query = new URLSearchParams(
    Object.entries(resto).filter(([, valor]) => valor)
  );

  let base = '/';
  if (category && !brand) {
    base = `/categoria/${category}`;
  } else if (brand && !category) {
    base = `/marca/${brand}`;
  } else {
    if (category) query.set('category', category);
    if (brand) query.set('brand', brand);
  }

  const busca = query.toString();
  return busca ? `${base}?${busca}` : base;
}

export default function ProductList() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [flavors, setFlavors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [totalPaginas, setTotalPaginas] = useState(1);
  const [searchParams] = useSearchParams();
  const { slug } = useParams();
  const { pathname } = useLocation();
  const navigate = useNavigate();

  const porCategoria = pathname.startsWith('/categoria/');
  const porMarca = pathname.startsWith('/marca/');

  // Os filtros moram na URL, nao no estado do componente. Assim um link de
  // categoria (do rodape, de um menu ou colado por outra pessoa) ja abre a
  // vitrine filtrada, e a busca pode ser compartilhada ou salva nos favoritos.
  const filters = {
    ...Object.fromEntries(
      CAMPOS_QUERY.map((campo) => [campo, searchParams.get(campo) ?? ''])
    ),
    category: porCategoria ? slug : searchParams.get('category') ?? '',
    brand: porMarca ? slug : searchParams.get('brand') ?? '',
  };
  const temFiltro = Object.values(filters).some(Boolean);
  const paginaAtual = Number(searchParams.get('page') ?? 1);

  const categoriaAtual = categories.find((c) => c.slug === filters.category);
  const marcaAtual = brands.find((b) => b.slug === filters.brand);

  // Título por página: sem isto, produto, carrinho e vitrine filtrada ficam
  // todos chamados "Loja Forja" na aba e no link compartilhado.
  let titulo = null;
  if (categoriaAtual) titulo = categoriaAtual.name;
  else if (marcaAtual) titulo = marcaAtual.name;
  else if (filters.search) titulo = `Busca: ${filters.search}`;
  usePageTitle(
    titulo,
    categoriaAtual?.description || (titulo ? `${titulo} na Loja Forja.` : null)
  );

  useEffect(() => {
    listCategories().then((d) => setCategories(d.results ?? d)).catch(() => {});
    listBrands().then((d) => setBrands(d.results ?? d)).catch(() => {});
    listFlavors().then(setFlavors).catch(() => setFlavors([]));
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = {};
    for (const campo of CAMPOS_QUERY) {
      const valor = searchParams.get(campo);
      if (valor) params[campo] = valor;
    }
    // Recalculados aqui a partir das mesmas fontes do efeito (rota e query),
    // em vez de lidos de `filters`: assim a lista de dependências fica
    // honesta, sem precisar silenciar o lint.
    const categoria = porCategoria ? slug : searchParams.get('category');
    const marca = porMarca ? slug : searchParams.get('brand');
    if (categoria) params.category = categoria;
    if (marca) params.brand = marca;
    const pagina = searchParams.get('page');
    if (pagina) params.page = pagina;

    listProducts(params)
      .then((data) => {
        const lista = data.results ?? data;
        setProducts(lista);
        setTotal(data.count ?? lista.length);
        // total_pages vem da propria API (core/pagination.py): o frontend nao
        // precisa saber o tamanho da pagina definido no Django para numerar.
        setTotalPaginas(data.total_pages ?? 1);
      })
      // Uma página inexistente na URL (?page=99) faz a API responder 404.
      // Sem isto a tela ficaria com os produtos da página anterior.
      .catch(() => {
        setProducts([]);
        setTotal(0);
        setTotalPaginas(1);
      })
      .finally(() => setLoading(false));
  }, [searchParams, porCategoria, porMarca, slug]);

  function handleChange(campo, valor) {
    // Trocar de filtro volta para a primeira página: continuar na página 3 de
    // um resultado novo costuma cair numa lista vazia.
    navigate(montarUrl({ ...filters, [campo]: valor }), { replace: true });
  }

  function irParaPagina(numero) {
    const url = montarUrl(filters);
    const separador = url.includes('?') ? '&' : '?';
    // Sem replace: trocar de página entra no histórico, então o botão voltar
    // do navegador faz o que a pessoa espera.
    navigate(numero > 1 ? `${url}${separador}page=${numero}` : url);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  return (
    <div>
      <h1>{categoriaAtual?.name ?? marcaAtual?.name ?? 'Suplementos'}</h1>
      {categoriaAtual?.description && (
        <p className="vitrine-descricao">{categoriaAtual.description}</p>
      )}

      <div className="filters">
        <input
          type="search"
          placeholder="Buscar produtos..."
          value={filters.search}
          onChange={(e) => handleChange('search', e.target.value)}
        />
        <select value={filters.category} onChange={(e) => handleChange('category', e.target.value)}>
          <option value="">Todas as categorias</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.slug}>{cat.name}</option>
          ))}
        </select>
        <select value={filters.brand} onChange={(e) => handleChange('brand', e.target.value)}>
          <option value="">Todas as marcas</option>
          {brands.map((brand) => (
            <option key={brand.id} value={brand.slug}>{brand.name}</option>
          ))}
        </select>
        {flavors.length > 0 && (
          <select value={filters.flavor} onChange={(e) => handleChange('flavor', e.target.value)}>
            <option value="">Todos os sabores</option>
            {flavors.map((sabor) => (
              <option key={sabor} value={sabor}>{sabor}</option>
            ))}
          </select>
        )}
        <select value={filters.ordering} onChange={(e) => handleChange('ordering', e.target.value)}>
          <option value="">Ordenar por</option>
          {/* Mais vendidos vem do histórico de pedidos não cancelados, não de
              um campo "destaque" que alguém marca na mão. */}
          <option value="-sales_count">Mais vendidos</option>
          <option value="effective_price">Menor preço</option>
          <option value="-effective_price">Maior preço</option>
          <option value="-created_at">Lançamentos</option>
          <option value="name">Nome (A-Z)</option>
        </select>
        <label className="filtro-estoque">
          <input
            type="checkbox"
            checked={filters.in_stock === 'true'}
            onChange={(e) => handleChange('in_stock', e.target.checked ? 'true' : '')}
          />
          Só em estoque
        </label>
        {temFiltro && (
          <button type="button" className="limpar-filtros" onClick={() => navigate('/')}>
            Limpar filtros
          </button>
        )}
      </div>

      {loading ? (
        <p>Carregando...</p>
      ) : (
        <>
          {total > 0 && (
            <p className="resultado-contagem">
              {total} {total === 1 ? 'produto encontrado' : 'produtos encontrados'}
            </p>
          )}

          <div className="product-grid">
            {products.length === 0 && <p>Nenhum produto encontrado.</p>}
            {products.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>

          <Paginacao
            paginaAtual={paginaAtual}
            totalPaginas={totalPaginas}
            onMudar={irParaPagina}
          />
        </>
      )}
    </div>
  );
}
