import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { createQuestion, listQuestions } from '../api/products';
import { useAuth } from '../context/AuthContext';

const MINIMO_PERGUNTA = 10;

function formatarData(iso) {
  return new Date(iso).toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  });
}

/**
 * Perguntas e respostas do produto.
 *
 * Separado das avaliações de propósito: avaliação é de quem já comprou e fala
 * do passado; pergunta é de quem travou numa dúvida que a página não
 * respondeu. Na mesma lista, as duas se atrapalham.
 *
 * A API só devolve o que a loja já respondeu, então aqui nunca aparece
 * pergunta pendurada no ar.
 */
export default function Perguntas({ slug }) {
  const [perguntas, setPerguntas] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState('');
  const [enviada, setEnviada] = useState(false);
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    setEnviada(false);
    setTexto('');
    setErro('');
    setCarregando(true);
    listQuestions(slug)
      .then(setPerguntas)
      .catch(() => setPerguntas([]))
      .finally(() => setCarregando(false));
  }, [slug]);

  async function enviar(evento) {
    evento.preventDefault();
    if (texto.trim().length < MINIMO_PERGUNTA) {
      setErro(`Escreva um pouco mais: pelo menos ${MINIMO_PERGUNTA} caracteres.`);
      return;
    }

    setEnviando(true);
    setErro('');
    try {
      await createQuestion(slug, texto.trim());
      // A pergunta não entra na lista: ela só é publicada depois de
      // respondida. Mostrá-la aqui daria a impressão de que já está no ar.
      setEnviada(true);
      setTexto('');
    } catch (falha) {
      setErro(
        falha.response?.data?.detail ??
          Object.values(falha.response?.data ?? {}).flat().join(' ') ??
          'Não consegui enviar sua pergunta. Tente de novo.'
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="perguntas">
      <h2>Perguntas e respostas</h2>

      {carregando ? (
        <p>Carregando perguntas...</p>
      ) : perguntas.length === 0 ? (
        <p className="perguntas-vazio">
          Ninguém perguntou sobre este produto ainda.
        </p>
      ) : (
        <ul className="pergunta-lista">
          {perguntas.map((item) => (
            <li key={item.id} className="pergunta">
              <div className="pergunta-texto">
                <span className="pergunta-marca" aria-hidden="true">P</span>
                <div>
                  <p>{item.question}</p>
                  <span className="pergunta-autor">
                    {item.author_name} · {formatarData(item.created_at)}
                  </span>
                </div>
              </div>
              <div className="pergunta-resposta">
                <span className="pergunta-marca" aria-hidden="true">R</span>
                <div>
                  <p>{item.answer}</p>
                  <span className="pergunta-autor">
                    Loja Forja · {formatarData(item.answered_at)}
                  </span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      {!isAuthenticated && (
        <p className="perguntas-login">
          <Link to="/login">Entre na sua conta</Link> para perguntar sobre este produto.
        </p>
      )}

      {isAuthenticated && !enviada && (
        <form className="pergunta-form" onSubmit={enviar}>
          <label htmlFor="nova-pergunta">Ficou com alguma dúvida?</label>
          <textarea
            id="nova-pergunta"
            rows={3}
            placeholder="Escreva sua pergunta sobre este produto"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
          />
          {erro && <p className="error-message">{erro}</p>}
          <button type="submit" className="checkout-button" disabled={enviando}>
            {enviando ? 'Enviando...' : 'Enviar pergunta'}
          </button>
        </form>
      )}

      {enviada && (
        <p className="success-message">
          Pergunta enviada. Ela aparece aqui quando a loja responder.
        </p>
      )}
    </section>
  );
}
