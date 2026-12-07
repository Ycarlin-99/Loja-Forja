import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import Estrelas from './Estrelas';

describe('Estrelas', () => {
  it('anuncia a nota para leitor de tela', () => {
    render(<Estrelas nota={4.3} />);
    expect(screen.getByRole('img', { name: 'Nota 4.3 de 5' })).toBeInTheDocument();
  });

  it('desenha sempre cinco estrelas, mesmo com nota baixa', () => {
    const { container } = render(<Estrelas nota={1} />);
    expect(container.querySelectorAll('svg.estrela')).toHaveLength(5);
  });

  it('mostra a contagem quando recebe o total', () => {
    render(<Estrelas nota={4.5} total={12} />);
    expect(screen.getByText('4.5 (12)')).toBeInTheDocument();
  });

  it('diz que não há avaliações quando o total é zero', () => {
    render(<Estrelas nota={0} total={0} />);
    expect(screen.getByText('sem avaliações')).toBeInTheDocument();
  });

  it('não quebra com nota ausente', () => {
    render(<Estrelas nota={null} total={0} />);
    expect(screen.getByRole('img', { name: 'Nota 0.0 de 5' })).toBeInTheDocument();
  });
});
