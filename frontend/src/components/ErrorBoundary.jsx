import { Component } from 'react';

/**
 * Impede que um erro de render apague o site inteiro.
 *
 * Sem isto, qualquer exceção dentro de um componente derruba a árvore toda e o
 * visitante fica com uma tela branca, sem mensagem e sem saída. Com o limite,
 * o erro fica contido e a pessoa ainda consegue voltar para a loja.
 *
 * Precisa ser classe: React só oferece componentDidCatch nessa forma.
 */
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { erro: null };
  }

  static getDerivedStateFromError(erro) {
    return { erro };
  }

  componentDidCatch(erro, info) {
    // Em produção, é aqui que entraria o envio para um serviço de registro.
    console.error('Erro na interface:', erro, info);
  }

  render() {
    if (!this.state.erro) return this.props.children;

    return (
      <div className="erro-fatal">
        <h1>Algo deu errado nesta página</h1>
        <p>
          O problema foi com a gente, não com você. Tente recarregar; se
          continuar, volte para a loja e tente de novo em instantes.
        </p>
        <div className="erro-fatal-acoes">
          <button
            type="button"
            className="checkout-button"
            onClick={() => window.location.reload()}
          >
            Recarregar
          </button>
          {/* Link comum, não <Link>: o roteador pode ser justamente o que
              quebrou, e aí navegar por ele não funcionaria. */}
          <a href="/" className="botao-cancelar">
            Voltar para a loja
          </a>
        </div>
      </div>
    );
  }
}
