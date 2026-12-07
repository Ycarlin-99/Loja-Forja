import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import Paginacao from './Paginacao';

describe('Paginacao', () => {
  it('não aparece quando só existe uma página', () => {
    const { container } = render(
      <Paginacao paginaAtual={1} totalPaginas={1} onMudar={() => {}} />
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('lista todas as páginas quando são poucas', () => {
    render(<Paginacao paginaAtual={1} totalPaginas={5} onMudar={() => {}} />);
    for (const n of [1, 2, 3, 4, 5]) {
      expect(screen.getByRole('button', { name: `Página ${n}` })).toBeInTheDocument();
    }
  });

  it('marca a página atual para leitor de tela', () => {
    render(<Paginacao paginaAtual={3} totalPaginas={5} onMudar={() => {}} />);
    expect(screen.getByRole('button', { name: 'Página 3' })).toHaveAttribute(
      'aria-current',
      'page'
    );
  });

  it('desabilita as setas nas pontas', () => {
    const { rerender } = render(
      <Paginacao paginaAtual={1} totalPaginas={5} onMudar={() => {}} />
    );
    expect(screen.getByRole('button', { name: 'Página anterior' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Próxima página' })).toBeEnabled();

    rerender(<Paginacao paginaAtual={5} totalPaginas={5} onMudar={() => {}} />);
    expect(screen.getByRole('button', { name: 'Próxima página' })).toBeDisabled();
  });

  it('corta com reticências quando há muitas páginas', () => {
    render(<Paginacao paginaAtual={10} totalPaginas={20} onMudar={() => {}} />);

    // Primeira, última e a vizinhança da atual continuam a um clique.
    for (const n of [1, 9, 10, 11, 20]) {
      expect(screen.getByRole('button', { name: `Página ${n}` })).toBeInTheDocument();
    }
    expect(screen.queryByRole('button', { name: 'Página 5' })).not.toBeInTheDocument();
    expect(screen.getAllByText('…').length).toBeGreaterThan(0);
  });

  it('avisa qual página foi escolhida', async () => {
    const aoMudar = vi.fn();
    render(<Paginacao paginaAtual={1} totalPaginas={5} onMudar={aoMudar} />);

    await userEvent.click(screen.getByRole('button', { name: 'Página 4' }));
    expect(aoMudar).toHaveBeenCalledWith(4);

    await userEvent.click(screen.getByRole('button', { name: 'Próxima página' }));
    expect(aoMudar).toHaveBeenCalledWith(2);
  });
});
