import { useEffect, useState } from 'react';
import ProductCard from '../components/ProductCard';
import { listBrands, listCategories, listProducts } from '../api/products';

export default function ProductList() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [filters, setFilters] = useState({ search: '', category: '', brand: '', ordering: '' });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listCategories().then((data) => setCategories(data.results ?? data));
    listBrands().then((data) => setBrands(data.results ?? data));
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = Object.fromEntries(Object.entries(filters).filter(([, value]) => value));
    listProducts(params)
      .then((data) => setProducts(data.results ?? data))
      .finally(() => setLoading(false));
  }, [filters]);

  function handleChange(field, value) {
    setFilters((prev) => ({ ...prev, [field]: value }));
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
          <option value="price">Menor preço</option>
          <option value="-price">Maior preço</option>
          <option value="name">Nome (A-Z)</option>
        </select>
      </div>

      {loading ? (
        <p>Carregando...</p>
      ) : (
        <div className="product-grid">
          {products.length === 0 && <p>Nenhum produto encontrado.</p>}
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </div>
  );
}
