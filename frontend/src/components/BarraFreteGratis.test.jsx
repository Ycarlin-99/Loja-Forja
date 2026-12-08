import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import BarraFreteGratis from './BarraFreteGratis';

// O carrinho é estado global com chamada de API. O que está em teste aqui é a
// decisão da faixa — aparecer, o que dizer e o quanto da barra preencher —,
// então o contexto entra dublado.
const carrinho = { cart: null };
vi.mock('../context/CartContext', () => ({
  useCart: () => carrinho,
}));

function montar() {
  return render(
    <MemoryRouter>
      <BarraFreteGratis />
    </MemoryRouter>
  );
}

describe('BarraFreteGratis', () => {
  beforeEach(() => {
    carrinho.cart = null;
  });

  it('não aparece sem carrinho carregado', () => {
    const { container } = montar();
    expect(container).toBeEmptyDOMElement();
  });

  it('não aparece com o carrinho vazio', () => {
    // Faixa fixa repetindo "frete grátis acima de X" é só uma tarja ocupando
    // o topo de quem ainda não escolheu nada.
    carrinho.cart = { items: [], items_total: '0.00', falta_para_frete_gratis: '299.00' };
    const { container } = montar();
    expect(container).toBeEmptyDOMElement();
  });

  it('diz quanto falta para o frete grátis', () => {
    carrinho.cart = {
      items: [{ id: 1 }],
      items_total: '200.00',
      falta_para_frete_gratis: '99.00',
    };
    montar();

    expect(screen.getByText(/99,00/)).toBeInTheDocument();
  });

  it('calcula o progresso sobre o alvo, não sobre o que falta', () => {
    // 200 de um alvo de 300 são 67%. Dividir pelo que falta daria 202%.
    carrinho.cart = {
      items: [{ id: 1 }],
      items_total: '200.00',
      falta_para_frete_gratis: '100.00',
    };
    montar();

    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '67');
  });

  it('comemora quando o frete já saiu de graça', () => {
    carrinho.cart = {
      items: [{ id: 1 }],
      items_total: '350.00',
      falta_para_frete_gratis: null,
    };
    montar();

    expect(screen.getByText(/Frete grátis liberado/)).toBeInTheDocument();
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
  });
});
