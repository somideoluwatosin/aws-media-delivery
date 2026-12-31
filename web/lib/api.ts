export type MediaItem = { id: string; size: number; uploadedAt: string; url: string };

const base = () => process.env.NEXT_PUBLIC_API_URL ?? "";

async function call<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(base() + path, {
    ...init,
    headers: { Authorization: token, "Content-Type": "application/json", ...init.headers },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error ?? `Request failed (${res.status})`);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const listMedia = (token: string) => call<{ items: MediaItem[] }>(token, "/media").then((r) => r.items);

export const deleteMedia = (token: string, id: string) =>
  call<void>(token, `/media/${encodeURIComponent(id)}`, { method: "DELETE" });

/** Ask the API for a presigned URL, then upload the file straight to S3. */
export async function uploadFile(token: string, file: File): Promise<void> {
  const { uploadUrl } = await call<{ uploadUrl: string }>(token, "/uploads", {
    method: "POST",
    body: JSON.stringify({ filename: file.name, contentType: file.type, size: file.size }),
  });
  const put = await fetch(uploadUrl, { method: "PUT", headers: { "Content-Type": file.type }, body: file });
  if (!put.ok) throw new Error(`Upload to S3 failed (${put.status})`);
}

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 ** 2).toFixed(1)} MB`;
}
