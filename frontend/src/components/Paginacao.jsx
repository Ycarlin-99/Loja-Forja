/**
 * Paginação numerada: a pessoa pula direto para a página que quiser.
 *
 * Com muitas páginas, mostrar todos os números viraria uma régua ilegível.
 * Então aparecem sempre a primeira, a última e a vizinhança da atual, com
 * reticências no meio — o alcance que importa continua a um clique.
 */
const LIMITE_SEM_CORTE = 7;

function montarItens(atual, total) {
  if (total <= LIMITE_SEM_CORTE) {
    return Array.from({ length: total }, (_, i) => ({ tipo: 'pagina', numero: i + 1 }));
  }

  const relevantes = [1, atual - 1, atual, atual + 1, total].filter(
    (n) => n >= 1 && n <= total
  );
  const unicas = [...new Set(relevantes)].sort((a, b) => a - b);

  const itens = [];
  let anterior = 0;
  for (const numero of unicas) {
    if (anterior && numero - anterior > 1) {
      itens.push({ tipo: 'intervalo' });
    }
    itens.push({ tipo: 'pagina', numero });
    anterior = numero;
  }
  return itens;
}

export default function Paginacao({ paginaAtual, totalPaginas, onMudar }) {
  if (!totalPaginas || totalPaginas <= 1) return null;

  const itens = montarItens(paginaAtual, totalPaginas);

  return (
    <nav className="paginacao" aria-label="Paginação dos produtos">
      <button
        type="button"
        className="paginacao-seta"
        onClick={() => onMudar(paginaAtual - 1)}
        disabled={paginaAtual <= 1}
        aria-label="Página anterior"
      >
        ←
      </button>

      {itens.map((item, indice) =>
        item.tipo === 'intervalo' ? (
          <span key={`intervalo-${indice}`} className="paginacao-intervalo" aria-hidden="true">
            …
          </span>
        ) : (
          <button
            key={item.numero}
            type="button"
            className={`paginacao-numero ${
              item.numero === paginaAtual ? 'paginacao-atual' : ''
            }`}
            onClick={() => onMudar(item.numero)}
            aria-label={`Página ${item.numero}`}
            aria-current={item.numero === paginaAtual ? 'page' : undefined}
          >
            {item.numero}
          </button>
        )
      )}

      <button
        type="button"
        className="paginacao-seta"
        onClick={() => onMudar(paginaAtual + 1)}
        disabled={paginaAtual >= totalPaginas}
        aria-label="Próxima página"
      >
        →
      </button>
    </nav>
  );
}
