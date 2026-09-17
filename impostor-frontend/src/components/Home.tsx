import { useState } from "react";
import * as api from "../lib/api";
import type { Sessao } from "../lib/session";
import { useToast } from "../ui/Toasts";

type Props = {
  codigoInicial: string;
  onEntrou: (s: Sessao) => void;
};

type Aba = "criar" | "entrar";

export default function Home({ codigoInicial, onEntrou }: Props) {
  const toast = useToast();
  const [aba, setAba] = useState<Aba>(codigoInicial ? "entrar" : "criar");

  const [apelido, setApelido] = useState("");
  const [categoria, setCategoria] = useState("");
  const [codigo, setCodigo] = useState(codigoInicial);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  function tratarErro(e: unknown) {
    if (e instanceof api.ApiError) {
      if (e.status === 404) return setErro("Código inválido — nenhuma sala com esse código.");
      if (e.status === 409) return setErro(String(e.detail));
      if (e.status === 422) return setErro("Verifique o apelido (1 a 24 caracteres).");
      if (e.status === 0) return setErro("Servidor fora do ar. Confira VITE_API_URL.");
      return setErro(String(e.detail));
    }
    setErro("Algo deu errado. Tente de novo.");
  }

  async function criar() {
    setErro(null);
    if (!apelido.trim()) return setErro("Escolha um apelido para entrar.");
    setOcupado(true);
    try {
      const r = await api.criarSessao(apelido.trim(), categoria || undefined);
      onEntrou({
        codigo: r.codigo,
        playerId: r.player_id,
        token: r.session_token,
        isHost: true,
      });
    } catch (e) {
      tratarErro(e);
    } finally {
      setOcupado(false);
    }
  }

  async function entrar() {
    setErro(null);
    const cod = codigo.trim().toUpperCase();
    if (!cod) return setErro("Digite o código da sala.");
    if (!apelido.trim()) return setErro("Escolha um apelido para entrar.");
    setOcupado(true);
    try {
      const r = await api.entrar(cod, apelido.trim());
      toast("Você entrou na sala.", "ok");
      onEntrou({
        codigo: r.codigo,
        playerId: r.player_id,
        token: r.session_token,
        isHost: false,
      });
    } catch (e) {
      tratarErro(e);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <main className="tela tela--home">
      <header className="marca">
        <h1 className="marca__titulo">Impostor</h1>
        <p className="marca__linha">
          Todo mundo recebe a mesma palavra secreta. Menos um. Descubra quem está
          blefando antes que o impostor escape.
        </p>
      </header>

      <div className="cartao">
        <div className="abas" role="tablist">
          <button
            role="tab"
            aria-selected={aba === "criar"}
            className={`aba ${aba === "criar" ? "aba--ativa" : ""}`}
            onClick={() => {
              setAba("criar");
              setErro(null);
            }}
          >
            Criar sala
          </button>
          <button
            role="tab"
            aria-selected={aba === "entrar"}
            className={`aba ${aba === "entrar" ? "aba--ativa" : ""}`}
            onClick={() => {
              setAba("entrar");
              setErro(null);
            }}
          >
            Entrar
          </button>
        </div>

        <label className="campo">
          <span className="campo__rotulo">Seu apelido</span>
          <input
            className="input"
            value={apelido}
            maxLength={24}
            placeholder="Como te chamam na mesa"
            onChange={(e) => setApelido(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && (aba === "criar" ? criar() : entrar())}
          />
        </label>

        {aba === "criar" ? (
          <label className="campo">
            <span className="campo__rotulo">Categoria das palavras</span>
            <select
              className="input"
              value={categoria}
              onChange={(e) => setCategoria(e.target.value)}
            >
              <option value="">Todas as categorias</option>
              {api.CATEGORIAS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <label className="campo">
            <span className="campo__rotulo">Código da sala</span>
            <input
              className="input input--codigo"
              value={codigo}
              maxLength={8}
              placeholder="ABCD"
              autoCapitalize="characters"
              onChange={(e) => setCodigo(e.target.value.toUpperCase())}
              onKeyDown={(e) => e.key === "Enter" && entrar()}
            />
          </label>
        )}

        {erro && <p className="erro">{erro}</p>}

        <button
          className="botao botao--primario"
          disabled={ocupado}
          onClick={aba === "criar" ? criar : entrar}
        >
          {ocupado
            ? "Só um segundo…"
            : aba === "criar"
              ? "Criar sala"
              : "Entrar na sala"}
        </button>
      </div>

      <p className="rodape">
        Precisa de pelo menos 3 jogadores para começar uma rodada.
      </p>
    </main>
  );
}
