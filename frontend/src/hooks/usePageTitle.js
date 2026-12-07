import { useEffect } from 'react';

const NOME_DA_LOJA = 'Loja Forja';
const DESCRICAO_PADRAO =
  'Proteínas, creatinas, pré-treinos e vitaminas das marcas que levam a sério quem treina.';

/**
 * Define o título e a descrição da página.
 *
 * Sem isto, toda página da loja se chama "Loja Forja": na aba do navegador, nos
 * favoritos, no histórico e no link compartilhado. Quem abre três produtos em
 * três abas não distingue uma da outra.
 *
 * É client-side, então só vale para quem executa JavaScript. Indexação de
 * buscador de verdade exigiria renderizar no servidor — outro projeto.
 */
export default function usePageTitle(titulo, descricao) {
  useEffect(() => {
    document.title = titulo ? `${titulo} · ${NOME_DA_LOJA}` : NOME_DA_LOJA;

    const meta = document.querySelector('meta[name="description"]');
    if (meta) {
      meta.setAttribute('content', descricao || DESCRICAO_PADRAO);
    }

    // Ao sair da página, volta ao título da loja: sem isso, navegar de um
    // produto para o carrinho deixaria o nome do produto na aba.
    return () => {
      document.title = NOME_DA_LOJA;
      if (meta) meta.setAttribute('content', DESCRICAO_PADRAO);
    };
  }, [titulo, descricao]);
}
