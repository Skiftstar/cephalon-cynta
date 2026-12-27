export const BASE_URL = "http://localhost:8080";

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(BASE_URL + path, options);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
