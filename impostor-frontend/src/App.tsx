import { useCallback, useState } from "react";
import Home from "./components/Home";
import Sala from "./components/Sala";
import * as api from "./lib/api";
import { lerSessao, limparSessao, salvarSessao, type Sessao } from "./lib/session";

function codigoDaUrl(): string {
  const c = new URLSearchParams(window.location.search).get("c");
  return (c ?? "").toUpperCase().slice(0, 8);
}

export default function App() {
  const [sessao, setSessao] = useState<Sessao | null>(() => lerSessao());
  const [codigoConvite] = useState(codigoDaUrl);

  const entrou = useCallback((s: Sessao) => {
    salvarSessao(s);
    setSessao(s);
  }, []);

  const sair = useCallback(async () => {
    const s = sessao;
    setSessao(null);
    limparSessao();
    if (window.history.replaceState) {
      window.history.replaceState({}, "", window.location.pathname);
    }
    if (s) {
      try {
        await api.sair(s.codigo, s.token);
      } catch {
        /* melhor-esforço: já saímos localmente */
      }
    }
  }, [sessao]);

  if (!sessao) {
    return <Home codigoInicial={codigoConvite} onEntrou={entrou} />;
  }

  return <Sala key={sessao.codigo} sessao={sessao} onSair={sair} />;
}
