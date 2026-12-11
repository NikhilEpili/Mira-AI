const TOKEN_KEY = "mira_access_token";
const NAME_KEY = "mira_display_name";
const ROLE_KEY = "mira_user_role";
const PUBLIC_ID_KEY = "mira_public_id";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setSession(
  token: string,
  displayName: string,
  role: string = "client",
  publicId?: string,
): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(NAME_KEY, displayName);
  localStorage.setItem(ROLE_KEY, role);
  if (publicId) {
    localStorage.setItem(PUBLIC_ID_KEY, publicId);
  }
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(NAME_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(PUBLIC_ID_KEY);
}

export function getDisplayName(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(NAME_KEY);
}

export function getRole(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ROLE_KEY);
}

export function getPublicId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(PUBLIC_ID_KEY);
}