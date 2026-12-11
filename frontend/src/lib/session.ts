import { apiFetch, User } from "@/lib/api";
import { getToken, setSession } from "@/lib/auth-storage";

export async function refreshSessionFromApi(): Promise<User | null> {
  const token = getToken();
  if (!token) return null;
  const me = await apiFetch<User>("/api/v1/auth/me", { token });
  setSession(token, me.display_name, me.role, me.public_id);
  return me;
}