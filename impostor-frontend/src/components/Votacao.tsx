import type { JogadorPublico } from "../lib/api";
import type { VoteProgress } from "../hooks/useJogo";

type Props = {
  jogadores: JogadorPublico[];
  meuId: string;
  meuVoto: string | null;
  progresso: VoteProgress | null;
  souHost: boolean;
  onVotar: (alvoId: string) => void;
  onRevelar: () => void;
};

export default function Votacao({
  jogadores,
  meuId,
  meuVoto,
  progresso,
  souHost,
  onVotar,
  onRevelar,
}: Props) {
  const alvos = jogadores.filter((j) => j.id !== meuId);
  const total = progresso?.total ?? jogadores.filter((j) => j.conectado).length;
  const recebidos = progresso?.recebidos ?? 0;
  const pct = total > 0 ? Math.round((recebidos / total) * 100) : 0;

  return (
    <section className="fase">
      <h2 className="titulo-secao">Quem é o impostor?</h2>
      <p className="subtitulo">
        {meuVoto ? "Voto registrado. Toque em outro nome para mudar." : "Toque em quem você acha que está blefando."}
      </p>

      <ul className="votos">
        {alvos.map((j) => {
          const escolhido = meuVoto === j.id;
          return (
            <li key={j.id}>
              <button
                className={`voto ${escolhido ? "voto--escolhido" : ""}`}
                aria-pressed={escolhido}
                onClick={() => onVotar(j.id)}
              >
                <span className="voto__nome">{j.apelido}</span>
                {escolhido && <span className="voto__check">seu voto</span>}
              </button>
            </li>
          );
        })}
      </ul>

      <div className="progresso">
        <div className="progresso__barra">
          <div className="progresso__preenchido" style={{ width: `${pct}%` }} />
        </div>
        <p className="progresso__texto">
          {recebidos} de {total} votaram
        </p>
      </div>

      {souHost && (
        <div className="acao-fixa">
          <button className="botao botao--secundario" onClick={onRevelar}>
            Revelar agora
          </button>
          <p className="dica">A revelação é automática quando todos votam.</p>
        </div>
      )}
    </section>
  );
}
