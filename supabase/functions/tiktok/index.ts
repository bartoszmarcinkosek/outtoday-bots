// OutToday ↔ TikTok (Content Posting API, zakres video.upload = szkic do skrzynki TikToka).
// Strona: https://outtodayapp.github.io/tiktok-connect.html (prywatna, noindex).
// Sekrety (z GitHub Secrets przez deploy-review.yml): TIKTOK_CLIENT_SECRET, TIKTOK_SANDBOX_CLIENT_SECRET, OT_SECRET_KEY.
// Publikujemy WYŁĄCZNIE na konto OutToday. Tokeny leżą w tabeli tiktok_auth (bez dostępu publicznego).

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") ?? "";
const KEY = Deno.env.get("OT_SECRET_KEY") ?? "";
const ALLOWED_ORIGINS = (Deno.env.get("OT_ALLOWED_ORIGINS") ?? "").split(",").map((s) => s.trim()).filter(Boolean);
// Po pierwszym połączeniu: open_id konta OutToday (oddzielone przecinkami). Puste = przyjmij pierwsze konto, potem tylko to samo.
const ALLOWED_OPEN_IDS = (Deno.env.get("TIKTOK_ALLOWED_OPEN_IDS") ?? "").split(",").map((s) => s.trim()).filter(Boolean);

const APPS: Record<string, { key: string; secret: string }> = {
  production: { key: "awz3pscoo6ybveef", secret: Deno.env.get("TIKTOK_CLIENT_SECRET") ?? "" },
  sandbox: { key: "sbawnr9ydghv9lw2b2", secret: Deno.env.get("TIKTOK_SANDBOX_CLIENT_SECRET") ?? "" },
};
const REDIRECT = "https://outtodayapp.github.io/tiktok-connect.html";
// Plik gotowego posta (bot podmienia go przed każdą wysyłką). Tylko nasza strona – nic z zewnątrz.
const POST_FILE = "https://outtodayapp.github.io/tiktok/latest.mp4";
const API = "https://open.tiktokapis.com/v2";

// Przechowywanie: prywatny kosz Supabase Storage „tiktok” (bez dostępu publicznego, tylko klucz tajny).
const SH = () => ({ apikey: KEY, Authorization: `Bearer ${KEY}` });
let bucketReady = false;
async function ensureBucket() {
  if (bucketReady) return;
  const r = await fetch(`${SUPABASE_URL}/storage/v1/bucket`, { method: "POST", headers: { ...SH(), "Content-Type": "application/json" }, body: JSON.stringify({ id: "tiktok", name: "tiktok", public: false }) });
  if (!r.ok) { const t = await r.text(); if (!/already exists|Duplicate|409/i.test(t + r.status)) throw new Error(`storage bucket ${r.status}: ${t.slice(0, 150)}`); }
  bucketReady = true;
}
async function getJson(name: string): Promise<any> {
  await ensureBucket();
  const r = await fetch(`${SUPABASE_URL}/storage/v1/object/tiktok/${name}`, { headers: SH() });
  if (r.status === 400 || r.status === 404) return null;
  if (!r.ok) throw new Error(`storage get ${r.status}`);
  return await r.json();
}
async function putJson(name: string, data: unknown) {
  await ensureBucket();
  const r = await fetch(`${SUPABASE_URL}/storage/v1/object/tiktok/${name}`, { method: "POST", headers: { ...SH(), "Content-Type": "application/json", "x-upsert": "true" }, body: JSON.stringify(data) });
  if (!r.ok) throw new Error(`storage put ${r.status}: ${(await r.text()).slice(0, 150)}`);
}

async function tokenCall(env: string, params: Record<string, string>) {
  const app = APPS[env];
  const body = new URLSearchParams({ client_key: app.key, client_secret: app.secret, ...params });
  const r = await fetch(`${API}/oauth/token/`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body });
  const j = await r.json();
  if (!r.ok || j.error) throw new Error(`tiktok token: ${j.error ?? r.status} ${j.error_description ?? ""}`);
  return j;
}

async function saveTokens(env: string, j: any, extra: Record<string, unknown> = {}) {
  const now = Date.now();
  const row = {
    env, open_id: j.open_id, scope: j.scope,
    access_token: j.access_token, refresh_token: j.refresh_token,
    access_expires_at: new Date(now + (j.expires_in ?? 86400) * 1000).toISOString(),
    refresh_expires_at: j.refresh_expires_in ? new Date(now + j.refresh_expires_in * 1000).toISOString() : null,
    updated_at: new Date(now).toISOString(), ...extra,
  };
  await putJson(`auth-${env}.json`, row);
}

async function current(env: string) {
  return await getJson(`auth-${env}.json`);
}

async function freshToken(env: string) {
  const row = await current(env);
  if (!row) throw new Error("Brak połączonego konta TikTok.");
  if (Date.parse(row.access_expires_at) - Date.now() > 5 * 60e3) return row;
  const j = await tokenCall(env, { grant_type: "refresh_token", refresh_token: row.refresh_token });
  await saveTokens(env, j, { display_name: row.display_name, avatar_url: row.avatar_url });
  return { ...row, access_token: j.access_token, open_id: j.open_id ?? row.open_id };
}

async function handle(b: any): Promise<{ status: number; data: unknown }> {
  const env = b.env === "sandbox" ? "sandbox" : "production";
  if (b.action === "status") {
    const row = await current(env);
    return { status: 200, data: row ? { connected: true, display_name: row.display_name, avatar_url: row.avatar_url, scope: row.scope } : { connected: false } };
  }
  if (!APPS[env].key || !APPS[env].secret) return { status: 503, data: { error: `Brak klucza aplikacji (${env}).` } };

  if (b.action === "config") return { status: 200, data: { client_key: APPS[env].key, redirect_uri: REDIRECT, scope: "user.info.basic,video.upload" } };

  if (b.action === "exchange") {
    const j = await tokenCall(env, { code: String(b.code ?? ""), grant_type: "authorization_code", redirect_uri: REDIRECT });
    const prev = await current(env);
    const allowed = ALLOWED_OPEN_IDS.length ? ALLOWED_OPEN_IDS : prev ? [prev.open_id] : [];
    if (allowed.length && !allowed.includes(j.open_id)) {
      await fetch(`${API}/oauth/revoke/`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ client_key: APPS[env].key, client_secret: APPS[env].secret, token: j.access_token }) });
      return { status: 403, data: { error: "To nie jest konto TikTok OutToday. Nic nie zapisano." } };
    }
    const u = await (await fetch(`${API}/user/info/?fields=open_id,display_name,avatar_url`, { headers: { Authorization: `Bearer ${j.access_token}` } })).json();
    const user = u?.data?.user ?? {};
    await saveTokens(env, j, { display_name: user.display_name ?? null, avatar_url: user.avatar_url ?? null });
    return { status: 200, data: { display_name: user.display_name, avatar_url: user.avatar_url, scope: j.scope } };
  }

  if (b.action === "upload") {
    // Zabezpieczenie: najwyżej jedna wysyłka na 10 minut.
    const log: any[] = (await getJson(`uploads-${env}.json`)) ?? [];
    if (log[0] && Date.now() - Date.parse(log[0].created_at) < 10 * 60e3) return { status: 429, data: { error: "Ostatnia wysyłka była przed chwilą. Spróbuj za 10 minut." } };
    const row = await freshToken(env);
    const vid = new Uint8Array(await (await fetch(POST_FILE, { cache: "no-store" })).arrayBuffer());
    const init = await (await fetch(`${API}/post/publish/inbox/video/init/`, {
      method: "POST",
      headers: { Authorization: `Bearer ${row.access_token}`, "Content-Type": "application/json; charset=UTF-8" },
      body: JSON.stringify({ source_info: { source: "FILE_UPLOAD", video_size: vid.length, chunk_size: vid.length, total_chunk_count: 1 } }),
    })).json();
    if (init?.error?.code && init.error.code !== "ok") throw new Error(`tiktok init: ${init.error.code} ${init.error.message}`);
    const { publish_id, upload_url } = init.data;
    const put = await fetch(upload_url, { method: "PUT", headers: { "Content-Type": "video/mp4", "Content-Length": String(vid.length), "Content-Range": `bytes 0-${vid.length - 1}/${vid.length}` }, body: vid });
    if (!put.ok) throw new Error(`tiktok upload ${put.status}`);
    await putJson(`uploads-${env}.json`, [{ open_id: row.open_id, file_url: POST_FILE, publish_id, created_at: new Date().toISOString() }, ...log].slice(0, 50));
    return { status: 200, data: { publish_id } };
  }

  if (b.action === "check" || b.action === "last") {
    const row = await freshToken(env);
    if (b.action === "last") { const log: any[] = (await getJson(`uploads-${env}.json`)) ?? []; b.publish_id = log[0]?.publish_id; }
    const s = await (await fetch(`${API}/post/publish/status/fetch/`, {
      method: "POST",
      headers: { Authorization: `Bearer ${row.access_token}`, "Content-Type": "application/json; charset=UTF-8" },
      body: JSON.stringify({ publish_id: String(b.publish_id ?? "") }),
    })).json();
    return { status: 200, data: { publish_id: b.publish_id, status: s?.data?.status, fail_reason: s?.data?.fail_reason, error: s?.error?.code !== "ok" ? s?.error : undefined } };
  }

  return { status: 400, data: { error: "Nieznana akcja." } };
}

function cors(origin: string | null): Record<string, string> {
  const allow = origin && (ALLOWED_ORIGINS.length === 0 || ALLOWED_ORIGINS.includes(origin)) ? origin : "null";
  return { "Access-Control-Allow-Origin": allow, "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "content-type, authorization, apikey, x-client-info", Vary: "Origin" };
}

Deno.serve(async (req) => {
  const h = cors(req.headers.get("origin"));
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
  if (req.method !== "POST") return new Response(JSON.stringify({ error: "POST only" }), { status: 405, headers: { ...h, "Content-Type": "application/json" } });
  try {
    const { status, data } = await handle(await req.json());
    return new Response(JSON.stringify(data), { status, headers: { ...h, "Content-Type": "application/json" } });
  } catch (e) {
    console.error(e);
    return new Response(JSON.stringify({ error: String((e as Error).message ?? e).slice(0, 200) }), { status: 500, headers: { ...h, "Content-Type": "application/json" } });
  }
});
