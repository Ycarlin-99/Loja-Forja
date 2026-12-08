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
  discount_percent: null,
  is_new: false,
  low_stock: false,
  // O bloco de preço vem calculado do servidor (backend/core/precos.py).
  preco: {
    total: '129.90',
    desconto_a_vista_percentual: 10,
    a_vista: '116.91',
    parcelamento: { vezes: 6, valor: '21.65', primeira: '21.65', total: '129.90' },
  },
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
    const { container } = montar({
      current_price: '109.90',
      list_price: '129.90',
      preco: { ...base.preco, total: '109.90' },
    });
    const riscado = container.querySelector('.preco-cheio');

    expect(riscado).toBeInTheDocument();
    expect(riscado).toHaveTextContent('129,90');
  });

  it('não inventa preço riscado sem promoção', () => {
    const { container } = montar();
    expect(container.querySelector('.preco-cheio')).not.toBeInTheDocument();
  });

  it('não risca um preço cheio igual ao cobrado', () => {
    // Riscar o mesmo número confunde em vez de informar.
    const { container } = montar({ list_price: '129.90' });
    expect(container.querySelector('.preco-cheio')).not.toBeInTheDocument();
  });

  it('mostra preço à vista e parcelamento', () => {
    montar();
    expect(screen.getByText(/116,91/)).toBeInTheDocument();
    expect(screen.getByText(/6x de R\$\s?21,65 sem juros/)).toBeInTheDocument();
  });

  it('mostra o preço mesmo sem o bloco pronto do servidor', () => {
    // Uma API mais antiga não deve apagar o preço da vitrine.
    const { container } = montar({ preco: undefined });
    expect(container.querySelector('.preco-valor')).toHaveTextContent('129,90');
  });

  it('mostra o selo de desconto com o percentual', () => {
    montar({ discount_percent: 18 });
    expect(screen.getByText('-18%')).toBeInTheDocument();
  });

  it('marca lançamento e últimas unidades', () => {
    montar({ is_new: true, low_stock: true });
    expect(screen.getByText('Lançamento')).toBeInTheDocument();
    expect(screen.getByText('Últimas unidades')).toBeInTheDocument();
  });

  it('não avisa "últimas unidades" de produto esgotado', () => {
    // O selo mandaria correr atrás de algo que não dá para comprar.
    montar({ in_stock: false, low_stock: true });
    expect(screen.queryByText('Últimas unidades')).not.toBeInTheDocument();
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
