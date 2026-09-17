// Persistência do "login implícito": token + codigo + player_id no localStorage.
// Ao dar refresh ou cair o wifi, o cliente reconecta e reemite join_room com o
// mesmo token — o servidor reassocia o socket ao jogador existente.

export type Sessao = {
  codigo: string;
  playerId: string;
  token: string;
  isHost: boolean;
};

const K_SESSAO = "impostor_sessao";
const K_PAPEL = "impostor_papel";

export function salvarSessao(s: Sessao): void {
  localStorage.setItem(K_SESSAO, JSON.stringify(s));
}

export function lerSessao(): Sessao | null {
  try {
    const raw = localStorage.getItem(K_SESSAO);
    return raw ? (JSON.parse(raw) as Sessao) : null;
  } catch {
    return null;
  }
}

export function limparSessao(): void {
  localStorage.removeItem(K_SESSAO);
  localStorage.removeItem(K_PAPEL);
}

// your_role NÃO é recuperável por REST (o segredo nunca vai no GET /sessoes).
// Guardamos o papel da rodada corrente localmente para sobreviver a um refresh
// no meio da partida. Só é válido enquanto a rodada bater.
export type PapelCache = {
  rodada: number;
  eh_impostor: boolean;
  palavra: string | null;
  dica: string | null;
};

export function salvarPapel(p: PapelCache): void {
  localStorage.setItem(K_PAPEL, JSON.stringify(p));
}

export function lerPapel(): PapelCache | null {
  try {
    const raw = localStorage.getItem(K_PAPEL);
    return raw ? (JSON.parse(raw) as PapelCache) : null;
  } catch {
    return null;
  }
}

export function limparPapel(): void {
  localStorage.removeItem(K_PAPEL);
}
