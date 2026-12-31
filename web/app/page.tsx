"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import type { CognitoUser } from "amazon-cognito-identity-js";
import { currentToken, setNewPassword, signIn, signOut } from "@/lib/auth";
import { deleteMedia, formatBytes, listMedia, uploadFile, type MediaItem } from "@/lib/api";

const ACCEPT = "image/jpeg,image/png,image/webp,video/mp4,application/pdf";
const displayName = (id: string) => id.replace(/^[0-9a-f]{32}-/, "");

function SignIn({ onToken }: { onToken: (t: string) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pending, setPending] = useState<CognitoUser | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (pending) {
        onToken(await setNewPassword(pending, password));
      } else {
        const r = await signIn(email, password);
        if (r.status === "ok") onToken(r.token);
        else { setPending(r.user); setPassword(""); }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <form className="card narrow" onSubmit={submit}>
        <h1>{pending ? "Choose a new password" : "Sign in"}</h1>
        <p className="muted">Private media dashboard</p>
        {!pending && (
          <>
            <label htmlFor="email">Email</label>
            <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
          </>
        )}
        <label htmlFor="password">{pending ? "New password" : "Password"}</label>
        <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
          autoComplete={pending ? "new-password" : "current-password"} minLength={pending ? 12 : undefined} />
        <div style={{ marginTop: 20 }}>
          <button type="submit" disabled={busy}>{busy ? "Please wait..." : pending ? "Save password" : "Sign in"}</button>
        </div>
        {error && <p className="error">{error}</p>}
      </form>
    </main>
  );
}

function Preview({ item }: { item: MediaItem }) {
  const name = displayName(item.id).toLowerCase();
  if (/\.(png|jpe?g|webp)$/.test(name)) return <img src={item.url} alt={displayName(item.id)} loading="lazy" />;
  if (name.endsWith(".mp4")) return <video src={item.url} muted controls preload="metadata" />;
  return <span>PDF</span>;
}

function Dashboard({ token, onSignOut }: { token: string; onSignOut: () => void }) {
  const [items, setItems] = useState<MediaItem[]>([]);
  const [status, setStatus] = useState("Loading...");
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      setItems(await listMedia(token));
      setStatus("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load media");
      setStatus("");
    }
  }, [token]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function onFiles(files: FileList | null) {
    if (!files?.length) return;
    setError("");
    for (const [i, file] of Array.from(files).entries()) {
      setStatus(`Uploading ${i + 1} of ${files.length}: ${file.name}`);
      try { await uploadFile(token, file); } catch (err) { setError(err instanceof Error ? err.message : "Upload failed"); }
    }
    await refresh();
  }

  async function remove(id: string) {
    if (!window.confirm(`Delete ${displayName(id)}?`)) return;
    try { await deleteMedia(token, id); await refresh(); } catch (err) { setError(err instanceof Error ? err.message : "Delete failed"); }
  }

  return (
    <main>
      <div className="row">
        <div>
          <h1>Media library</h1>
          <p className="muted">{items.length} file{items.length === 1 ? "" : "s"} · links expire after 15 minutes</p>
        </div>
        <button className="ghost" onClick={onSignOut}>Sign out</button>
      </div>
      <div className="drop">
        <input type="file" multiple accept={ACCEPT} onChange={(e) => { void onFiles(e.target.files); e.target.value = ""; }} />
        <p className="muted">JPEG, PNG, WebP, MP4 or PDF, up to 100 MB</p>
      </div>
      {status && <p className="muted">{status}</p>}
      {error && <p className="error">{error}</p>}
      <div className="grid">
        {items.map((item) => (
          <div className="tile" key={item.id}>
            <a className="thumb" href={item.url} target="_blank" rel="noreferrer"><Preview item={item} /></a>
            <div className="meta">
              <div className="name" title={displayName(item.id)}>{displayName(item.id)}</div>
              <div className="row">
                <span className="muted">{formatBytes(item.size)} · {new Date(item.uploadedAt).toLocaleDateString("en-GB")}</span>
                <button className="danger" onClick={() => void remove(item.id)}>Delete</button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </main>
  );
}

export default function Home() {
  const [token, setToken] = useState<string | null | undefined>(undefined);
  useEffect(() => { void currentToken().then(setToken); }, []);
  if (token === undefined) return <main><p className="muted">Loading...</p></main>;
  if (!token) return <SignIn onToken={setToken} />;
  return <Dashboard token={token} onSignOut={() => { signOut(); setToken(null); }} />;
}
