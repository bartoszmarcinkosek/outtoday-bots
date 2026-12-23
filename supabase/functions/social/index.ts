// OutToday: zatwierdzanie cotygodniowych postów (przyciski z maila → https://outtodayapp.github.io/social-review.html).
// Token z maila = podpis HMAC (ten sam klucz co funkcja review, rodzaj „sp”). Bez ważnego podpisu nic się nie zmienia.
// Stan posta: prywatny kosz Storage „social-state”, plik <id>.json (pisze go też bot bot/social/flow.py).

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") ?? "";
const KEY = Deno.env.get("OT_SECRET_KEY") ?? "";
const ALLOWED_ORIGINS = (Deno.env.get("OT_ALLOWED_ORIGINS") ?? "").split(",").map((s) => s.trim()).filter(Boolean);
const enc = new TextEncoder();

function b64url(bytes: Uint8Array): string {
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function fromB64url(s: string): Uint8Array {
  const pad = s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4);
  return Uint8Array.from(atob(pad), (c) => c.charCodeAt(0));
}
async function hmac(key: string, data: string): Promise<Uint8Array> {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(data)));
}
async function verify(token: string): Promise<string | null> {
  const [body, sig] = (token || "").split(".");
  if (!body || !sig) return null;
  const secret = b64url(await hmac(KEY, "outtoday-review-v1"));
  const expected = b64url(await hmac(secret, body));
  if (expected.length !== sig.length) return null;
  let diff = 0;
  for (let i = 0; i < sig.length; i++) diff |= expected.charCodeAt(i) ^ sig.charCodeAt(i);
  if (diff) return null;
  try {
    const t = JSON.parse(new TextDecoder().decode(fromB64url(body)));
    if (t.k !== "sp" || !t.exp || t.exp * 1000 < Date.now() || !/^\d{4}-\d{2}-\d{2}-[a-z]+$/.test(t.id)) return null;
    return t.id;
  } catch { return null; }
}

const SH = () => ({ apikey: KEY, Authorization: `Bearer ${KEY}` });
async function getState(id: string) {
  const r = await fetch(`${SUPABASE_URL}/storage/v1/object/social-state/${id}.json`, { headers: SH() });
  return r.ok ? await r.json() : null;
}
async function putState(st: any) {
  st.updated_at = new Date().toISOString();
  const r = await fetch(`${SUPABASE_URL}/storage/v1/object/social-state/${st.id}.json`, {
    method: "POST", headers: { ...SH(), "Content-Type": "application/json", "x-upsert": "true" }, body: JSON.stringify(st),
  });
  if (!r.ok) throw new Error(`storage ${r.status}`);
}

const KIND: Record<string, string> = { weekend: "This weekend in the UAE", free: "Free this week", deals: "Brunches & deals", app: "OutToday app" };

async function handle(b: any): Promise<{ status: number; data: unknown }> {
  const id = await verify(String(b.t ?? ""));
  if (!id) return { status: 401, data: { error: "Link jest nieważny albo wygasł." } };
  const st = await getState(id);
  if (!st) return { status: 404, data: { error: "Nie ma takiego posta." } };
  const view = { kind: KIND[st.kind] ?? st.kind, date: st.date, version: st.version, status: st.status, by: st.decided_by, hour: st.hour ?? 17, format: st.format ?? null,
    images: [...(st.urls?.carousel ?? []), ...(st.urls?.image ? [st.urls.image] : [])], reel: st.urls?.reel ?? null };
  if (b.action === "view") return { status: 200, data: view };
  if (b.action === "approve") {
    if (st.status !== "pending") return { status: 409, data: { ...view, error: `Ten post ma już stan: ${st.status}.` } };
    st.status = "approved"; st.approved_at = new Date().toISOString(); st.decided_by = String(b.who ?? "").slice(0, 40);
    await putState(st); return { status: 200, data: { ...view, status: "approved" } };
  }
  if (b.action === "reject") {
    if (st.status !== "pending" && st.status !== "approved") return { status: 409, data: { ...view, error: `Ten post ma już stan: ${st.status}.` } };
    st.status = "rejected"; st.note = String(b.note ?? "").slice(0, 500); st.rebuilt = false; st.decided_by = String(b.who ?? "").slice(0, 40);
    await putState(st); return { status: 200, data: { ...view, status: "rejected" } };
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
    return new Response(JSON.stringify({ error: "Błąd serwera. Spróbuj za chwilę." }), { status: 500, headers: { ...h, "Content-Type": "application/json" } });
  }
});
