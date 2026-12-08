import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import Preco, { formatarReal } from './Preco';

const completo = {
  total: '199.90',
  desconto_a_vista_percentual: 10,
  a_vista: '179.91',
  parcelamento: { vezes: 6, valor: '33.31', primeira: '33.35', total: '199.90' },
};

describe('formatarReal', () => {
  it('usa vírgula decimal e o símbolo do real', () => {
    expect(formatarReal('199.90').replace(/ /g, ' ')).toBe('R$ 199,90');
  });

  it('não engole o centavo zero', () => {
    // '12.9' viria do Decimal cru e apareceria como R$ 12,9 na tela.
    expect(formatarReal('12.9')).toMatch(/12,90/);
  });

  it('devolve null para valor inválido em vez de "R$ NaN"', () => {
    expect(formatarReal('abacaxi')).toBeNull();
  });
});

describe('Preco', () => {
  it('mostra os três números que a loja anuncia', () => {
    render(<Preco preco={completo} precoCheio="249.90" />);

    expect(screen.getByText(/249,90/)).toBeInTheDocument();
    expect(screen.getByText(/199,90/)).toBeInTheDocument();
    expect(screen.getByText(/179,91/)).toBeInTheDocument();
    expect(screen.getByText(/6x de R\$\s?33,31 sem juros/)).toBeInTheDocument();
  });

  it('avisa quando a primeira parcela é diferente', () => {
    // Sem esta linha a soma das parcelas não fecha com o total e parece
    // erro de conta.
    render(<Preco preco={completo} />);
    expect(screen.getByText(/1ª de R\$\s?33,35/)).toBeInTheDocument();
  });

  it('não repete a primeira parcela quando a divisão é exata', () => {
    render(
      <Preco
        preco={{
          ...completo,
          parcelamento: { vezes: 6, valor: '20.00', primeira: '20.00', total: '120.00' },
        }}
      />
    );
    expect(screen.queryByText(/1ª de/)).not.toBeInTheDocument();
  });

  it('omite o preço à vista quando o desconto está desligado', () => {
    render(<Preco preco={{ total: '199.90', a_vista: null, parcelamento: null }} />);

    expect(screen.getByText(/199,90/)).toBeInTheDocument();
    expect(screen.queryByText(/Pix/)).not.toBeInTheDocument();
  });

  it('não renderiza nada sem bloco de preço', () => {
    const { container } = render(<Preco preco={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});
