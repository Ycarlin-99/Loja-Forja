import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { createReview, listReviews } from '../api/products';
import { useAuth } from '../context/AuthContext';
import Estrelas, { Estrela } from './Estrelas';

const MINIMO_COMENTARIO = 10;

function formatarData(iso) {
  return new Date(iso).toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  });
}

export default function Avaliacoes({ slug, media, total }) {
  const [avaliacoes, setAvaliacoes] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [nota, setNota] = useState(0);
  const [titulo, setTitulo] = useState('');
  const [comentario, setComentario] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState('');
  const [enviada, setEnviada] = useState(false);
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    setEnviada(false);
    setCarregando(true);
    listReviews(slug)
      .then(setAvaliacoes)
      .catch(() => setAvaliacoes([]))
      .finally(() => setCarregando(false));
  }, [slug]);

  async function enviar(evento) {
    evento.preventDefault();
    if (nota < 1) {
      setErro('Escolha uma nota de 1 a 5 estrelas.');
      return;
    }
    if (comentario.trim().length < MINIMO_COMENTARIO) {
      setErro(`Escreva um pouco mais: pelo menos ${MINIMO_COMENTARIO} caracteres.`);
      return;
    }

    setEnviando(true);
    setErro('');
    try {
      const nova = await createReview(slug, {
        rating: nota,
        title: titulo.trim(),
        comment: comentario.trim(),
      });
      // Entra no topo da lista sem recarregar: a pessoa vê o próprio texto
      // publicado, que é a confirmação que ela espera.
      setAvaliacoes((atuais) => [nova, ...atuais]);
      setEnviada(true);
      setNota(0);
      setTitulo('');
      setComentario('');
    } catch (falha) {
      setErro(
        falha.response?.data?.detail ??
          Object.values(falha.response?.data ?? {}).flat().join(' ') ??
          'Não consegui enviar sua avaliação. Tente de novo.'
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="avaliacoes">
      <header className="avaliacoes-topo">
        <h2>Avaliações</h2>
        {total > 0 ? (
          <Estrelas nota={media} total={total} />
        ) : (
          <span className="avaliacoes-vazio">Ainda não há avaliações deste produto.</span>
        )}
      </header>

      {!isAuthenticated && (
        <p className="avaliacoes-login">
          <Link to="/login">Entre na sua conta</Link> para avaliar este produto.
        </p>
      )}

      {isAuthenticated && !enviada && (
        <form className="avaliacao-form" onSubmit={enviar}>
          <fieldset className="nota-escolha">
            <legend>Sua nota</legend>
            {[1, 2, 3, 4, 5].map((valor) => (
              <button
                key={valor}
                type="button"
                className={`nota-botao ${valor <= nota ? 'nota-ativa' : ''}`}
                onClick={() => setNota(valor)}
                aria-label={`${valor} ${valor === 1 ? 'estrela' : 'estrelas'}`}
                aria-pressed={valor === nota}
              >
                {/* Uma estrela por botão. O componente Estrelas desenha o
                    conjunto de cinco e aqui renderizaria 25. */}
                <Estrela />
              </button>
            ))}
          </fieldset>

          <input
            type="text"
            placeholder="Título (opcional)"
            maxLength={120}
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            aria-label="Título da avaliação"
          />
          <textarea
            rows={4}
            placeholder="O que você achou do produto?"
            value={comentario}
            onChange={(e) => setComentario(e.target.value)}
            aria-label="Seu comentário"
          />

          {erro && <p className="error-message">{erro}</p>}

          <button type="submit" className="checkout-button" disabled={enviando}>
            {enviando ? 'Enviando...' : 'Enviar avaliação'}
          </button>
        </form>
      )}

      {enviada && (
        <p className="success-message">Avaliação publicada. Obrigado!</p>
      )}

      {carregando ? (
        <p>Carregando avaliações...</p>
      ) : (
        <ul className="avaliacao-lista">
          {avaliacoes.map((a) => (
            <li key={a.id} className="avaliacao">
              <div className="avaliacao-cabecalho">
                <Estrelas nota={a.rating} tamanho="pequena" />
                <strong>{a.author_name}</strong>
                {a.verified_purchase && (
                  <span className="selo-verificado">compra verificada</span>
                )}
                <span className="avaliacao-data">{formatarData(a.created_at)}</span>
              </div>
              {a.title && <h3>{a.title}</h3>}
              <p>{a.comment}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
