/**
 * O bloco de preço como loja brasileira mostra: três números, não um.
 *
 * Preço cheio riscado, preço à vista (Pix/boleto, com desconto) e o parcelado.
 * Quem compara preço de suplemento compara esses três — anunciar só o valor
 * cheio faz a loja parecer mais cara do que é.
 *
 * As contas vêm prontas do servidor (`backend/core/precos.py`). O componente
 * não calcula desconto nem parcela: se calculasse, o dia em que o percentual
 * mudar daria um número na vitrine e outro no fechamento.
 */

export function formatarReal(valor) {
  const numero = Number(valor);
  if (Number.isNaN(numero)) return null;
  return numero.toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  });
}

export default function Preco({ preco, precoCheio, tamanho = 'normal' }) {
  if (!preco) return null;

  const { total, a_vista: aVista, parcelamento, desconto_a_vista_percentual: percentual } = preco;
  // Só risca o preço cheio quando ele é de fato maior: mandar os dois iguais
  // mostraria um valor riscado idêntico ao cobrado, que confunde em vez de
  // informar.
  const riscar = precoCheio && Number(precoCheio) > Number(total);

  return (
    <div className={`preco preco-${tamanho}`}>
      {riscar && <span className="preco-cheio">{formatarReal(precoCheio)}</span>}

      <strong className="preco-valor">{formatarReal(total)}</strong>

      {aVista && (
        <span className="preco-a-vista">
          {formatarReal(aVista)} <small>no Pix ou boleto ({percentual}% off)</small>
        </span>
      )}

      {parcelamento && (
        <span className="preco-parcelado">
          ou {parcelamento.vezes}x de {formatarReal(parcelamento.valor)} sem juros
          {/* A sobra dos centavos vai na primeira parcela. Sem esta linha, a
              soma das parcelas não fecha com o total e parece erro de conta. */}
          {parcelamento.primeira !== parcelamento.valor && (
            <small> (1ª de {formatarReal(parcelamento.primeira)})</small>
          )}
        </span>
      )}
    </div>
  );
}
