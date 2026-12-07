import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import ProductCard from './ProductCard';

const base = {
  id: 1,
  name: 'Whey Protein',
  slug: 'whey-protein',
  brand: 'Growth',
  current_price: '129.90',
  list_price: null,
  has_price_range: false,
  variant_count: 1,
  in_stock: true,
  primary_image: 'http://localhost:8000/media/whey.png',
  rating_average: null,
  review_count: 0,
};

function montar(extra = {}) {
  return render(
    <MemoryRouter>
      <ProductCard product={{ ...base, ...extra }} />
    </MemoryRouter>
  );
}

describe('ProductCard', () => {
  it('leva para a página do produto', () => {
    montar();
    expect(screen.getByRole('link')).toHaveAttribute('href', '/produtos/whey-protein');
  });

  // O preço riscado é procurado pela classe, não pelo texto: o valor pode
  // coincidir com o preço normal e o teste passaria sem o risco existir.
  it('mostra o preço cheio riscado quando há promoção', () => {
    const { container } = montar({ current_price: '109.90', list_price: '129.90' });
    const riscado = container.querySelector('.product-card-price-old');

    expect(riscado).toBeInTheDocument();
    expect(riscado).toHaveTextContent('R$ 129.90');
  });

  it('não inventa preço riscado sem promoção', () => {
    const { container } = montar();
    expect(container.querySelector('.product-card-price-old')).not.toBeInTheDocument();
  });

  it('avisa "a partir de" quando as variações têm preços diferentes', () => {
    montar({ has_price_range: true, variant_count: 3 });
    expect(screen.getByText('a partir de')).toBeInTheDocument();
    expect(screen.getByText('3 opções')).toBeInTheDocument();
  });

  it('não mostra contagem de opções para produto de variação única', () => {
    montar();
    expect(screen.queryByText(/opções/)).not.toBeInTheDocument();
  });

  it('marca o produto esgotado', () => {
    montar({ in_stock: false });
    expect(screen.getByText('Fora de estoque')).toBeInTheDocument();
  });

  it('só mostra estrelas quando alguém avaliou', () => {
    montar();
    expect(screen.queryByRole('img', { name: /Nota/ })).not.toBeInTheDocument();

    montar({ rating_average: 4.5, review_count: 8 });
    expect(screen.getByRole('img', { name: 'Nota 4.5 de 5' })).toBeInTheDocument();
  });

  it('cai no texto alternativo quando não há imagem', () => {
    montar({ primary_image: null });
    expect(screen.getByText('Sem imagem')).toBeInTheDocument();
  });
});
