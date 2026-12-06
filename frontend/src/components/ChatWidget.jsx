import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { askAssistant } from '../api/assistant';

// Uma sugestão de cada tipo de ajuda, para a pessoa perceber de cara que o
// chat não serve só para indicar produto.
const SUGESTOES = [
  'Quero ganhar massa muscular',
  'Cadê o meu pedido?',
  'Não consigo finalizar a compra',
];

const PADRAO_LINK = /\[([^\]]+)\]\(([^)]+)\)/g;

// O assistente responde com links em markdown. Em vez de injetar HTML, a
// funcao quebra o texto e monta elementos React - assim nao existe caminho de
// XSS pela resposta do modelo. Links que nao sejam internos viram texto puro,
// para uma URL inventada nunca tirar a pessoa do site.
function comLinks(texto) {
  const partes = [];
  let ultimo = 0;
  let achado;

  PADRAO_LINK.lastIndex = 0;
  while ((achado = PADRAO_LINK.exec(texto)) !== null) {
    if (achado.index > ultimo) {
      partes.push(texto.slice(ultimo, achado.index));
    }
    const [bruto, rotulo, destino] = achado;
    if (destino.startsWith('/')) {
      partes.push(
        <Link key={`${achado.index}-${destino}`} to={destino}>
          {rotulo}
        </Link>
      );
    } else {
      partes.push(rotulo);
    }
    ultimo = achado.index + bruto.length;
  }

  if (ultimo < texto.length) {
    partes.push(texto.slice(ultimo));
  }
  return partes;
}

export default function ChatWidget() {
  const [aberto, setAberto] = useState(false);
  const [mensagens, setMensagens] = useState([]);
  const [rascunho, setRascunho] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState('');
  const fimDaLista = useRef(null);
  const campo = useRef(null);

  useEffect(() => {
    fimDaLista.current?.scrollIntoView({ block: 'end' });
  }, [mensagens, carregando, erro]);

  useEffect(() => {
    if (aberto) campo.current?.focus();
  }, [aberto]);

  useEffect(() => {
    if (!aberto) return undefined;
    function aoTeclar(evento) {
      if (evento.key === 'Escape') setAberto(false);
    }
    window.addEventListener('keydown', aoTeclar);
    return () => window.removeEventListener('keydown', aoTeclar);
  }, [aberto]);

  async function perguntar(texto) {
    const limpo = texto.trim();
    if (!limpo || carregando) return;

    // O servidor nao guarda a conversa: o historico inteiro vai a cada
    // pergunta, e e so dele que o assistente se lembra.
    const novas = [...mensagens, { role: 'user', content: limpo }];
    setMensagens(novas);
    setRascunho('');
    setErro('');
    setCarregando(true);

    try {
      const dados = await askAssistant(
        novas.map(({ role, content }) => ({ role, content }))
      );
      setMensagens([
        ...novas,
        { role: 'assistant', content: dados.reply, produtos: dados.produtos ?? [] },
      ]);
    } catch (falha) {
      // A pergunta fica na tela de proposito, para a pessoa poder tentar de novo.
      setErro(
        falha.response?.data?.detail ??
          'Nao consegui falar com o assistente agora. Tente novamente em instantes.'
      );
    } finally {
      setCarregando(false);
    }
  }

  if (!aberto) {
    return (
      <button
        type="button"
        className="chat-fab"
        onClick={() => setAberto(true)}
        aria-label="Abrir o assistente de IA da loja"
      >
        {/* Balão com faísca: diz "conversa" e "IA" sem depender do texto,
            que some na versão estreita do botão no celular. */}
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="currentColor"
            d="M12 3c4.97 0 9 3.36 9 7.5S16.97 18 12 18c-.82 0-1.61-.09-2.36-.27L5.5 20v-3.3C3.37 15.31 3 13.02 3 10.5C3 6.36 7.03 3 12 3Z"
          />
          <path
            fill="#fff"
            d="M12 6.4l.86 2.24 2.24.86-2.24.86L12 12.6l-.86-2.24-2.24-.86 2.24-.86L12 6.4Z"
          />
        </svg>
        <span>Falar com a IA</span>
      </button>
    );
  }

  return (
    <section className="chat-panel" aria-label="Assistente da Loja Forja">
      <header className="chat-head">
        <div>
          <strong>
            Assistente Forja <span className="chat-selo">IA</span>
          </strong>
          <span>Produtos, pedidos e problemas no site</span>
        </div>
        <button type="button" onClick={() => setAberto(false)} aria-label="Fechar o assistente">
          ✕
        </button>
      </header>

      <div className="chat-corpo">
        {mensagens.length === 0 && (
          <div className="chat-bolha chat-de-bot">
            <p>
              Olá! Sou o assistente de IA da Loja Forja. Posso ajudar em três coisas:
            </p>
            <ul className="chat-lista">
              <li>escolher o suplemento certo para o seu objetivo</li>
              <li>consultar um pedido seu e o status do pagamento</li>
              <li>resolver algo que não funcionou no site ou na compra</li>
            </ul>
            <div className="chat-sugestoes">
              {SUGESTOES.map((sugestao) => (
                <button key={sugestao} type="button" onClick={() => perguntar(sugestao)}>
                  {sugestao}
                </button>
              ))}
            </div>
          </div>
        )}

        {mensagens.map((mensagem, indice) => (
          <div
            key={indice}
            className={`chat-bolha ${
              mensagem.role === 'user' ? 'chat-de-pessoa' : 'chat-de-bot'
            }`}
          >
            {mensagem.content.split('\n\n').map((paragrafo, i) => (
              <p key={i}>{comLinks(paragrafo)}</p>
            ))}

            {mensagem.produtos?.length > 0 && (
              <div className="chat-produtos">
                {mensagem.produtos.map((produto) => (
                  <Link key={produto.link} to={produto.link} onClick={() => setAberto(false)}>
                    {produto.nome}
                    <span>R$ {produto.preco}</span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        ))}

        {carregando && (
          <p className="chat-status" role="status">
            Procurando no catálogo...
          </p>
        )}
        {erro && (
          <p className="chat-status chat-erro" role="alert">
            {erro}
          </p>
        )}
        <div ref={fimDaLista} />
      </div>

      <form
        className="chat-forma"
        onSubmit={(evento) => {
          evento.preventDefault();
          perguntar(rascunho);
        }}
      >
        <input
          ref={campo}
          type="text"
          value={rascunho}
          maxLength={2000}
          placeholder="Pergunte alguma coisa..."
          onChange={(evento) => setRascunho(evento.target.value)}
          aria-label="Sua pergunta"
        />
        <button type="submit" disabled={carregando || !rascunho.trim()}>
          Enviar
        </button>
      </form>

      <p className="chat-aviso">
        Respostas geradas por IA. Não substituem orientação de nutricionista ou médico.
      </p>
    </section>
  );
}
