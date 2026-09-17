// REST = comandos que mudam estado. A resposta só confirma que o comando foi
// aceito; o resultado para todos chega via WebSocket.

const BASE =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ??
  "http://localhost:8000";

export class ApiError extends Error {
  constructor(public status: number, public detail: unknown) {
    super(typeof detail === "string" ? detail : "erro na API");
    this.name = "ApiError";
  }
}

async function req<T>(
  path: string,
  init: RequestInit = {},
  token?: string,
): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["X-Session-Token"] = token;

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { ...headers, ...(init.headers as Record<string, string>) },
    });
  } catch {
    throw new ApiError(0, "sem conexão com o servidor");
  }

  const body = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const detail = (body as { detail?: unknown } | null)?.detail ?? res.statusText;
    throw new ApiError(res.status, detail);
  }
  return body as T;
}

export const CATEGORIAS = [
  "comidas",
  "filmes",
  "profissoes",
  "lugares",
  "animais",
] as const;
export type Categoria = (typeof CATEGORIAS)[number];

export type CriarResp = {
  codigo: string;
  player_id: string;
  session_token: string;
  is_host: boolean;
};

export type JogadorPublico = {
  id: string;
  apelido: string;
  is_host: boolean;
  conectado: boolean;
};

export type EstadoResp = {
  codigo: string;
  status: string;
  host_id: string;
  categoria: string | null;
  rodada: number;
  jogador_que_comeca_id: string | null;
  jogadores: JogadorPublico[];
};

export const criarSessao = (apelido: string, categoria?: string) =>
  req<CriarResp>("/sessoes", {
    method: "POST",
    body: JSON.stringify({ apelido, categoria: categoria || undefined }),
  });

export const entrar = (codigo: string, apelido: string) =>
  req<CriarResp>(`/sessoes/${codigo}/entrar`, {
    method: "POST",
    body: JSON.stringify({ apelido }),
  });

export const estado = (codigo: string) =>
  req<EstadoResp>(`/sessoes/${codigo}`, { method: "GET" });

export const iniciar = (codigo: string, token: string) =>
  req<{ status: string; rodada: number }>(
    `/sessoes/${codigo}/iniciar`,
    { method: "POST" },
    token,
  );

export const abrirVotacao = (codigo: string, token: string) =>
  req<{ status: string }>(`/sessoes/${codigo}/votacao`, { method: "POST" }, token);

export const votar = (codigo: string, alvoId: string, token: string) =>
  req<{ ok: true }>(
    `/sessoes/${codigo}/votar`,
    { method: "POST", body: JSON.stringify({ alvo_id: alvoId }) },
    token,
  );

export const revelar = (codigo: string, token: string) =>
  req<{ status: string; vencedor: string }>(
    `/sessoes/${codigo}/revelar`,
    { method: "POST" },
    token,
  );

export const novaRodada = (codigo: string, token: string) =>
  req<{ status: string }>(`/sessoes/${codigo}/nova-rodada`, { method: "POST" }, token);

export const sair = (codigo: string, token: string) =>
  req<{ ok: true }>(`/sessoes/${codigo}/sair`, { method: "DELETE" }, token);
