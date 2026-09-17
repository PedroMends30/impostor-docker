import type { JogadorPublico } from "../lib/api";
import { useToast } from "../ui/Toasts";

type Props = {
  codigo: string;
  jogadores: JogadorPublico[];
  meuId: string;
  souHost: boolean;
  categoria: string | null;
  onIniciar: () => void;
  onAtualizar: () => void;
};

export default function Lobby({
  codigo,
  jogadores,
  meuId,
  souHost,
  categoria,
  onIniciar,
  onAtualizar,
}: Props) {
  const toast = useToast();
  const conectados = jogadores.filter((j) => j.conectado).length;
  const todosConectados = jogadores.length > 0 && conectados === jogadores.length;
  const podeIniciar = jogadores.length >= 3 && todosConectados;

  async function copiar(texto: string, msg: string) {
    try {
      await navigator.clipboard.writeText(texto);
      toast(msg, "ok");
    } catch {
      toast("Copie manualmente: " + texto);
    }
  }

  const link = `${window.location.origin}${window.location.pathname}?c=${codigo}`;

  return (
    <section className="fase">
      <div className="convite">
        <p className="convite__legenda">Chame a galera com este código</p>
        <div className="convite__codigo">{codigo}</div>
        <div className="convite__botoes">
          <button className="botao botao--secundario" onClick={() => copiar(codigo, "Código copiado.")}>
            Copiar código
          </button>
          <button className="botao botao--secundario" onClick={() => copiar(link, "Link copiado.")}>
            Copiar link
          </button>
        </div>
        {categoria && <p className="convite__categoria">Categoria: {categoria}</p>}
      </div>

      <div className="jogadores">
        <div className="jogadores__cabecalho">
          <h2 className="titulo-secao">
            Na mesa <span className="contador">{jogadores.length}</span>
          </h2>
          <button className="botao botao--fantasma botao--pequeno" onClick={onAtualizar}>
            Atualizar
          </button>
        </div>
        <ul className="lista">
          {jogadores.map((j) => (
            <li key={j.id} className="lista__item">
              <span className={`ponto ${j.conectado ? "ponto--on" : "ponto--off"}`} />
              <span className="lista__nome">
                {j.apelido}
                {j.id === meuId && <span className="etiqueta">você</span>}
              </span>
              {j.is_host && <span className="etiqueta etiqueta--host">host</span>}
            </li>
          ))}
        </ul>
      </div>

      {souHost ? (
        <div className="acao-fixa">
          <button
            className="botao botao--primario"
            disabled={!podeIniciar}
            onClick={onIniciar}
          >
            Iniciar rodada
          </button>
          {!podeIniciar && (
            <p className="dica">
              {jogadores.length < 3
                ? `Faltam ${3 - jogadores.length} para o mínimo de 3 jogadores.`
                : "Espere todos ficarem online antes de iniciar — quem entra depois não recebe a palavra."}
            </p>
          )}
        </div>
      ) : (
        <p className="dica dica--centro">Aguardando o host iniciar a rodada…</p>
      )}
    </section>
  );
}
