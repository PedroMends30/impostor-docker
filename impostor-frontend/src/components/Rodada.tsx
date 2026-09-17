import type { Papel } from "../hooks/useJogo";

type Props = {
  papel: Papel | null;
  papelPerdido: boolean;
  rodada: number;
  ordem: string[];
  quemComeca: string | null;
  nome: (id: string | null) => string;
  souHost: boolean;
  onAbrirVotacao: () => void;
};

export default function Rodada({
  papel,
  papelPerdido,
  rodada,
  ordem,
  quemComeca,
  nome,
  souHost,
  onAbrirVotacao,
}: Props) {
  return (
    <section className="fase">
      <p className="rodada-num">Rodada {rodada}</p>

      {papel ? (
        papel.eh_impostor ? (
          <div className="papel papel--impostor" role="figure" aria-label="Você é o impostor">
            <p className="papel__marca">Você é o impostor</p>
            {papel.dica ? (
              <>
                <p className="papel__legenda">Sua única pista</p>
                <p className="papel__dica">{papel.dica}</p>
                <p className="papel__nota">
                  Você não sabe a palavra exata. Use a pista para blefar sem se entregar.
                </p>
              </>
            ) : (
              <p className="papel__nota">
                Não sabe a palavra. Escute as dicas, blefe junto e não se entregue.
              </p>
            )}
          </div>
        ) : (
          <div className="papel papel--palavra" role="figure" aria-label="Sua palavra secreta">
            <p className="papel__legenda">A palavra é</p>
            <p className="papel__palavra">{papel.palavra}</p>
            <p className="papel__nota">
              Dê uma dica que prove que você sabe — sem entregar de graça ao impostor.
            </p>
          </div>
        )
      ) : papelPerdido ? (
        <div className="papel papel--vazio">
          <p className="papel__legenda">Sem palavra nesta rodada</p>
          <p className="papel__nota">
            Você entrou depois do início. O papel não é recuperável agora — você
            joga a partir da próxima rodada.
          </p>
        </div>
      ) : (
        <div className="papel papel--vazio">
          <p className="papel__legenda">Distribuindo os papéis…</p>
        </div>
      )}

      {ordem.length > 0 && (
        <div className="ordem">
          <p className="ordem__titulo">
            Ordem de fala — começa <strong>{nome(quemComeca)}</strong>
          </p>
          <ol className="ordem__lista">
            {ordem.map((id) => (
              <li key={id} className="ordem__item">
                {nome(id)}
              </li>
            ))}
          </ol>
        </div>
      )}

      {souHost && (
        <div className="acao-fixa">
          <button className="botao botao--primario" onClick={onAbrirVotacao}>
            Abrir votação
          </button>
          <p className="dica">Abra quando todos já tiverem dado suas dicas.</p>
        </div>
      )}
    </section>
  );
}
