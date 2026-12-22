import { apiFetch, restoreSession, User } from "@/lib/api";
import { getCsrfToken, getToken, setSession } from "@/lib/auth-storage";

export async function refreshSessionFromApi(): Promise<User | null> {
  const token = getToken() ?? (await restoreSession());
  if (!token) return null;
  const me = await apiFetch<User>("/api/v1/auth/me", { token });
  setSession(token, me.display_name, me.role, me.public_id, getCsrfToken() ?? undefined);
  return me;
}
