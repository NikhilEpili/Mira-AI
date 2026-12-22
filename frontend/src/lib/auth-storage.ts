const NAME_KEY = "mira_display_name";
const ROLE_KEY = "mira_user_role";
const PUBLIC_ID_KEY = "mira_public_id";
const CSRF_KEY = "mira_csrf";

let accessTokenMemory: string | null = null;
let csrfTokenMemory: string | null = null;

export function getToken(): string | null {
  return accessTokenMemory;
}

export function getCsrfToken(): string | null {
  if (csrfTokenMemory) {
    return csrfTokenMemory;
  }
  if (typeof window === "undefined") {
    return null;
  }
  const stored = sessionStorage.getItem(CSRF_KEY);
  if (stored) {
    csrfTokenMemory = stored;
  }
  return stored;
}

export function setSession(
  token: string,
  displayName: string,
  role: string = "client",
  publicId?: string,
  csrfToken?: string,
): void {
  accessTokenMemory = token;
  const csrf = csrfToken ?? getCsrfToken();
  if (csrf) {
    csrfTokenMemory = csrf;
    if (typeof window !== "undefined") {
      sessionStorage.setItem(CSRF_KEY, csrf);
    }
  }
  if (typeof window === "undefined") return;
  sessionStorage.setItem(NAME_KEY, displayName);
  sessionStorage.setItem(ROLE_KEY, role);
  if (publicId) {
    sessionStorage.setItem(PUBLIC_ID_KEY, publicId);
  }
  localStorage.removeItem("mira_access_token");
  localStorage.removeItem(NAME_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(PUBLIC_ID_KEY);
}

export function clearSession(): void {
  accessTokenMemory = null;
  csrfTokenMemory = null;
  if (typeof window === "undefined") return;
  sessionStorage.removeItem(NAME_KEY);
  sessionStorage.removeItem(ROLE_KEY);
  sessionStorage.removeItem(PUBLIC_ID_KEY);
  sessionStorage.removeItem(CSRF_KEY);
  localStorage.removeItem("mira_access_token");
  localStorage.removeItem(NAME_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(PUBLIC_ID_KEY);
}

export function getDisplayName(): string | null {
  if (typeof window === "undefined") return null;
  return sessionStorage.getItem(NAME_KEY);
}

export function getRole(): string | null {
  if (typeof window === "undefined") return null;
  return sessionStorage.getItem(ROLE_KEY);
}

export function getPublicId(): string | null {
  if (typeof window === "undefined") return null;
  return sessionStorage.getItem(PUBLIC_ID_KEY);
}