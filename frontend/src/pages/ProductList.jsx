import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import Paginacao from '../components/Paginacao';
import ProductCard from '../components/ProductCard';
import { listBrands, listCategories, listProducts } from '../api/products';

const CAMPOS = ['search', 'category', 'brand', 'ordering', 'in_stock'];

export default function ProductList() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [totalPaginas, setTotalPaginas] = useState(1);
  const [searchParams, setSearchParams] = useSearchParams();

  // Os filtros moram na URL, nao no estado do componente. Assim um link de
  // categoria (do rodape, de um menu ou colado por outra pessoa) ja abre a
  // vitrine filtrada, e a busca pode ser compartilhada ou salva nos favoritos.
  const filters = Object.fromEntries(CAMPOS.map((campo) => [campo, searchParams.get(campo) ?? '']));
  const temFiltro = CAMPOS.some((campo) => filters[campo]);
  const paginaAtual = Number(searchParams.get('page') ?? 1);

  useEffect(() => {
    listCategories().then((data) => setCategories(data.results ?? data));
    listBrands().then((data) => setBrands(data.results ?? data));
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = {};
    for (const campo of CAMPOS) {
      const valor = searchParams.get(campo);
      if (valor) params[campo] = valor;
    }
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
  }, [searchParams]);

  function handleChange(field, value) {
    const proximos = { ...filters, [field]: value };
    // Reconstruir a partir de `filters` descarta o `page`: ao trocar de filtro
    // a busca volta para a primeira pagina, senao continuar na pagina 3 de um
    // resultado novo costuma cair numa lista vazia.
    // replace evita encher o historico a cada tecla digitada na busca; os links
    // de categoria continuam navegaveis normalmente porque sao <Link>.
    setSearchParams(
      Object.fromEntries(Object.entries(proximos).filter(([, valor]) => valor)),
      { replace: true }
    );
  }

  function irParaPagina(numero) {
    const proximos = Object.fromEntries(
      Object.entries(filters).filter(([, valor]) => valor)
    );
    if (numero > 1) proximos.page = String(numero);
    // Sem replace: trocar de pagina entra no historico, entao o botao voltar
    // do navegador faz o que a pessoa espera.
    setSearchParams(proximos);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  return (
    <div>
      <h1>Suplementos</h1>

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
        <select value={filters.ordering} onChange={(e) => handleChange('ordering', e.target.value)}>
          <option value="">Ordenar por</option>
          <option value="effective_price">Menor preço</option>
          <option value="-effective_price">Maior preço</option>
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
          <button type="button" className="limpar-filtros" onClick={() => setSearchParams({}, { replace: true })}>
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
