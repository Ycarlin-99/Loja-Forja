import { Link, useLocation } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { formatarReal } from './Preco';

/**
 * Faixa no topo dizendo quanto falta para o frete sair de graça.
 *
 * O número já existia, mas só aparecia dentro do carrinho — ou seja, depois de
 * a pessoa decidir o que levar. Aqui ele acompanha a navegação, que é quando
 * ainda dá para somar mais um item.
 *
 * Fica fora da tela quando não há o que dizer (carrinho vazio ou frete já
 * grátis): faixa fixa repetindo "frete grátis acima de X" vira só uma tarja
 * ocupando o topo.
 */
export default function BarraFreteGratis() {
  const { cart } = useCart();
  const { pathname } = useLocation();

  const falta = cart?.falta_para_frete_gratis;
  const temItens = (cart?.items?.length ?? 0) > 0;

  if (!temItens) return null;
  // No próprio carrinho a mesma frase já aparece ao lado dos totais, que é
  // onde a decisão de somar mais um item acontece. Duas vezes na mesma tela
  // não insiste: só ocupa espaço.
  if (pathname === '/carrinho') return null;

  if (!falta) {
    return (
      <div className="barra-frete barra-frete-ok" role="status">
        Frete grátis liberado neste carrinho.{' '}
        <Link to="/carrinho">Finalizar compra</Link>
      </div>
    );
  }

  const alvo = Number(cart.items_total) + Number(falta);
  // Quanto do caminho já foi feito, para a barra ter largura. Limitado a 100
  // porque arredondamento de centavo pode passar de 1.
  const progresso = Math.min(100, Math.round((Number(cart.items_total) / alvo) * 100));

  return (
    <div className="barra-frete" role="status">
      <span>
        Faltam <strong>{formatarReal(falta)}</strong> para o frete sair de graça.
      </span>
      <span
        className="barra-frete-trilha"
        role="progressbar"
        aria-valuenow={progresso}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Progresso para o frete grátis"
      >
        <span className="barra-frete-progresso" style={{ width: `${progresso}%` }} />
      </span>
    </div>
  );
}
