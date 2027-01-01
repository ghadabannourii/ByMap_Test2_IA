/**
 * Client HTTP centralisé pour le backend Copilot Pro.
 *
 * Responsabilités :
 * - Lire VITE_API_URL depuis les variables d'environnement Vite.
 * - Ajouter les headers communs (Content-Type).
 * - Traduire les réponses HTTP en erreurs TypeScript typées.
 * - Fournir des méthodes get/post/patch génériques et typées.
 *
 * Pourquoi un client centralisé plutôt que fetch() direct ?
 * - Un seul endroit pour changer la base URL.
 * - Gestion des erreurs uniforme (pas de try/catch dans chaque service).
 * - Facilite les tests (on peut mocker ce module).
 */

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/**
 * Erreur retournée par le backend sous la forme :
 * { "error": "not_found", "detail": "Offre introuvable : xyz" }
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly errorCode: string,
    public readonly detail: string,
  ) {
    super(detail);
    this.name = "ApiError";
  }
}

/** Vérifie si une erreur est une ApiError avec un code spécifique. */
export function isApiError(err: unknown, code?: string): err is ApiError {
  if (!(err instanceof ApiError)) return false;
  return code === undefined || err.errorCode === code;
}

// ── Helpers internes ─────────────────────────────────────────────────────────

async function handleResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    // 204 No Content → retourner undefined casté
    if (response.status === 204) return undefined as unknown as T;
    return response.json() as Promise<T>;
  }

  // Tenter de parser le corps d'erreur structuré du backend
  let errorCode = "unknown_error";
  let detail = `Erreur HTTP ${response.status}`;

  try {
    const body = await response.json();
    errorCode = body.error ?? errorCode;
    detail = body.detail ?? detail;
  } catch {
    // Corps non-JSON — on garde les valeurs par défaut
  }

  throw new ApiError(response.status, errorCode, detail);
}

function buildUrl(path: string, params?: Record<string, string | number | undefined>): string {
  const url = new URL(`${API_BASE_URL}${path}`);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

// ── API publique ──────────────────────────────────────────────────────────────

export const apiClient = {
  async get<T>(
    path: string,
    params?: Record<string, string | number | undefined>,
  ): Promise<T> {
    const response = await fetch(buildUrl(path, params), {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    return handleResponse<T>(response);
  },

  async post<T>(path: string, body?: unknown): Promise<T> {
    const response = await fetch(buildUrl(path), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    return handleResponse<T>(response);
  },

  async patch<T>(path: string, body?: unknown): Promise<T> {
    const response = await fetch(buildUrl(path), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    return handleResponse<T>(response);
  },
};
