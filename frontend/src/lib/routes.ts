const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export function isPublicId(value: string | null | undefined): value is string {
  return typeof value === "string" && UUID_RE.test(value);
}

export function clientPath(publicId: string, section?: string): string {
  const base = `/client/${publicId}`;
  return section ? `${base}/${section}` : base;
}

export function trainerPath(publicId: string, section?: string): string {
  const base = `/trainer/${publicId}`;
  return section ? `${base}/${section}` : base;
}

export function trainerClientPath(trainerPublicId: string, clientPublicId: string): string {
  return `/trainer/${trainerPublicId}/clients/${clientPublicId}`;
}

export function homePathForUser(role: string, publicId: string): string {
  return role === "trainer" ? trainerPath(publicId) : clientPath(publicId);
}