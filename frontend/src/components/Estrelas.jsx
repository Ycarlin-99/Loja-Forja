/**
 * Mostra uma nota de 0 a 5 em estrelas.
 *
 * Desenhadas com SVG e um gradiente de corte, e não com caracteres ★/☆: assim
 * meia estrela é possível (4,3 não é 4 nem 5) e o tamanho não depende da fonte
 * instalada na máquina de quem visita.
 */
export function Estrela({ preenchimento = 1, id = 'unica' }) {
  const idGradiente = `estrela-${id}`;
  const cheia = preenchimento >= 0.99;
  const vazia = preenchimento <= 0.01;

  return (
    <svg viewBox="0 0 24 24" className="estrela" aria-hidden="true">
      {!cheia && !vazia && (
        <defs>
          <linearGradient id={idGradiente}>
            <stop offset={`${preenchimento * 100}%`} stopColor="currentColor" />
            <stop offset={`${preenchimento * 100}%`} stopColor="transparent" />
          </linearGradient>
        </defs>
      )}
      <path
        d="M12 2.5l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.4l-5.8 3 1.1-6.5L2.6 9.3l6.5-.9L12 2.5z"
        fill={cheia ? 'currentColor' : vazia ? 'none' : `url(#${idGradiente})`}
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export default function Estrelas({ nota, total, tamanho = 'normal' }) {
  const valor = Number(nota) || 0;

  return (
    <span className={`estrelas estrelas-${tamanho}`}>
      <span
        className="estrelas-desenho"
        role="img"
        aria-label={`Nota ${valor.toFixed(1)} de 5`}
      >
        {[0, 1, 2, 3, 4].map((i) => (
          <Estrela
            key={i}
            id={`${tamanho}-${i}-${Math.round(valor * 10)}`}
            preenchimento={Math.min(Math.max(valor - i, 0), 1)}
          />
        ))}
      </span>
      {total !== undefined && (
        <span className="estrelas-total">
          {total === 0 ? 'sem avaliações' : `${valor.toFixed(1)} (${total})`}
        </span>
      )}
    </span>
  );
}
