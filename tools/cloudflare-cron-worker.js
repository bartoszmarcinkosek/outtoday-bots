// OutToday – punktualny „budzik” dla botów GitHuba (Cloudflare Worker, darmowy plan).
// Harmonogram GitHuba spóźnia się 5–8 h albo nie rusza; ten Worker o stałej porze uruchamia boty przez workflow_dispatch.
// Token GitHuba jest w Cloudflare jako sekret GH_TOKEN (nigdy w kodzie). Decyzja Bartosza 1.12.2026.
// Godziny w UTC (Dubaj = UTC+4). Klucze PLAN muszą być identyczne z wpisami w Settings → Triggers → Cron Triggers.
const REPO = "bartoszmarcinkosek/outtoday-bots";
const PLAN = {
  "17 20 * * *": [                      // 00:17 Dubaj – nocne boty (zadanie Claude 00:27 jest zapasem)
    ["events-bot.yml", { dry_run: "false" }],
    ["instagram.yml", { dry_run: "false", limit: "500" }],
    ["content-ai-check.yml", { recheck: "200" }],
    ["nightly-check.yml", {}],
  ],
  "30 22 * * *": [                      // 02:30 Dubaj – po content-ai-check (nie mogą działać razem)
    ["quality-daily.yml", {}],
    ["app-errors.yml", {}],
  ],
  "20 9 * * SUN": [                     // niedziela 13:20 Dubaj – raport tygodniowy e-mailem
    ["weekly-report.yml", {}],
  ],
};

// 20.12.2026: posty social (plan claude/tygodniowe-posty-plan.md). Jeden cron „*/15 8-17 * * MON,WED,THU,SAT” (UTC, pon/śr/czw/sob):
// 08:00 UTC (12:00 ZEA) budowa posta, pozostałe kwadranse sprawdzanie (zatwierdzenie → publikacja od 17:00 ZEA).
const SOCIAL_CRON = "*/15 8-17 * * *";   // od 20.12 codziennie (podgląd dzień wcześniej); wdrożona wersja rozpoznaje go po "*/15" + "8-17"

async function dispatchNow(env, wf, inputs) {
  const d = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${env.GH_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "outtoday-cron",
               "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs }),
  });
  return `${wf} ${inputs.mode}: ${d.status === 204 ? "uruchomiony" : "BŁĄD " + d.status}`;
}

async function dispatch(env, wf, inputs) {
  const h = {
    Authorization: `Bearer ${env.GH_TOKEN}`,
    Accept: "application/vnd.github+json",
    "User-Agent": "outtoday-cron",
    "X-GitHub-Api-Version": "2022-11-28",
  };
  // Nie uruchamiaj drugi raz, jeśli ten bot działa albo ruszył w ostatnich 6 godzinach (koszt AI).
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/runs?per_page=3`, { headers: h });
  if (r.ok) {
    const j = await r.json();
    const busy = (j.workflow_runs || []).some(
      (x) => x.status !== "completed" || Date.now() - Date.parse(x.run_started_at || x.created_at) < 6 * 3600e3
    );
    if (busy) return `${wf}: pominięty (już działał)`;
  }
  const d = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/dispatches`, {
    method: "POST",
    headers: { ...h, "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs }),
  });
  return `${wf}: ${d.status === 204 ? "uruchomiony" : "BŁĄD " + d.status + " " + (await d.text()).slice(0, 200)}`;
}

export default {
  async scheduled(event, env, ctx) {
    const c = event.cron.trim().split(/\s+/);
    if (event.cron.trim() === SOCIAL_CRON || (c[0] === "*/15" && c[1] === "8-17")) {
      const t = new Date(event.scheduledTime);
      const mode = t.getUTCHours() === 8 && t.getUTCMinutes() < 5 ? "build" : "poll";
      console.log(await dispatchNow(env, "social.yml", { mode }));
      return;
    }
    // Cloudflare może zapisać „SUN” jako liczbę – dopasowanie po minucie i godzinie, gdy pełny napis się nie zgadza.
    const f = event.cron.trim().split(/\s+/);
    const key = PLAN[event.cron] ? event.cron : Object.keys(PLAN).find((k) => k.split(" ")[0] === f[0] && k.split(" ")[1] === f[1]);
    const jobs = key ? PLAN[key] : [];
    const out = [];
    for (const [wf, inputs] of jobs) out.push(await dispatch(env, wf, inputs));
    console.log(`${event.cron} → ${out.join(" | ") || "brak zadań dla tego crona"}`);
  },
  // Adres Workera jest publiczny, więc tu NIC nie uruchamiamy – tylko informacja.
  async fetch() {
    return new Response("OutToday cron działa. Boty uruchamiane tylko o ustalonych godzinach.", {
      headers: { "content-type": "text/plain; charset=utf-8" },
    });
  },
};
