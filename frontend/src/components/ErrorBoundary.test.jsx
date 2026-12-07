import { render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import ErrorBoundary from './ErrorBoundary';

function Explode() {
  throw new Error('falha proposital');
}

describe('ErrorBoundary', () => {
  beforeEach(() => {
    // React registra o erro no console mesmo quando capturado; silenciar
    // evita poluir a saída da suíte com um erro que é esperado.
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('mostra o conteúdo normal quando nada quebra', () => {
    render(
      <ErrorBoundary>
        <p>tudo certo</p>
      </ErrorBoundary>
    );
    expect(screen.getByText('tudo certo')).toBeInTheDocument();
  });

  it('troca a tela branca por uma mensagem quando um filho quebra', () => {
    render(
      <ErrorBoundary>
        <Explode />
      </ErrorBoundary>
    );

    expect(screen.getByText('Algo deu errado nesta página')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Recarregar' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Voltar para a loja' })).toHaveAttribute(
      'href',
      '/'
    );
  });
});
