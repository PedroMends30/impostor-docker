import type { ResultsEvt } from "../lib/socket";

type Props = {
  resultado: ResultsEvt;
  nome: (id: string | null) => string;
  souHost: boolean;
  onNovaRodada: () => void;
};

export default function Resultado({ resultado, nome, souHost, onNovaRodada }: Props) {
  const grupoVenceu = resultado.vencedor === "GRUPO";
  const votos = Object.entries(resultado.votos);

  return (
    <section className="fase">
      <div className={`veredito ${grupoVenceu ? "veredito--grupo" : "veredito--impostor"}`}>
        <p className="veredito__titulo">
          {grupoVenceu ? "O grupo cravou o impostor" : "O impostor escapou"}
        </p>
        <p className="veredito__sub">
          {grupoVenceu
            ? "Vocês concordaram e acertaram."
            : "Faltou consenso — ou vocês miraram na pessoa errada."}
        </p>
      </div>

      <div className="revelacao">
        <div className="revelacao__linha">
          <span className="revelacao__rotulo">Impostor</span>
          <span className="revelacao__valor">{nome(resultado.impostor_id)}</span>
        </div>
        <div className="revelacao__linha">
          <span className="revelacao__rotulo">Palavra</span>
          <span className="revelacao__valor">{resultado.palavra}</span>
        </div>
      </div>

      {votos.length > 0 && (
        <div className="mapa-votos">
          <p className="mapa-votos__titulo">Como votaram</p>
          <ul className="lista">
            {votos.map(([votante, alvo]) => (
              <li key={votante} className="lista__item lista__item--voto">
                <span className="lista__nome">{nome(votante)}</span>
                <span className="seta-voto">votou em</span>
                <span
                  className={`lista__nome ${alvo === resultado.impostor_id ? "acerto" : ""}`}
                >
                  {nome(alvo)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {souHost ? (
        <div className="acao-fixa">
          <button className="botao botao--primario" onClick={onNovaRodada}>
            Nova rodada
          </button>
        </div>
      ) : (
        <p className="dica dica--centro">Aguardando o host começar a próxima rodada…</p>
      )}
    </section>
  );
}
