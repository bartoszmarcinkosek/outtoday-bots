"""OutToday – obieg posta: budowa → podgląd w mailu → zatwierdzenie → publikacja 17:00 ZEA (Instagram, Facebook).

Tryby:
  build  – (12:00 ZEA w dni postów) buduje post, wgrywa pliki do Supabase Storage (kosz publiczny „social”), wysyła mail z podglądem.
  poll   – (co 15 min 12:30–21:00 ZEA) odrzucony z uwagą → nowa wersja i nowy mail; zatwierdzony i ≥17:00 → publikacja; po 21:00 bez decyzji → nic.
Stan posta: prywatny kosz „social-state”, plik <post_id>.json (status: pending/approved/rejected/published/expired).
Decyzje zapisuje funkcja Supabase „social” (przyciski z maila → https://outtodayapp.github.io/social-review.html).
Sekrety: SUPABASE_URL, SUPABASE_SECRET_KEY, MAIL_USER, MAIL_PASSWORD, SOCIAL_MAIL_TO, ANTHROPIC_API_KEY, META_TOKEN (publikacja), IG_USER_ID, FB_PAGE_ID."""
import random, argparse, datetime as dt, json, os, secrets, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import post as P
import render as R  # noqa: E402

SB = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
KEY = os.environ.get("SUPABASE_SECRET_KEY", "").strip()
PAGE = "https://outtodayapp.github.io/social-review.html"
G = "https://graph.facebook.com/v22.0"
H = lambda: {"apikey": KEY, "Authorization": f"Bearer {KEY}"}  # noqa: E731
PUBLISH_FROM, PUBLISH_UNTIL = 17, 21   # ZEA
KIND_PL = {"weekend": "This weekend in the UAE (czw)", "nye": "New Year's Eve & weekend (wt 29.12)", "xmas": "Christmas & Boxing Day feasts (czw 24.12)", "mix": "Christmas & this weekend", "fest": "Świąteczny kafelek", "free": "Free this week (pon)", "deals": "Brunches & deals (śr)", "app": "Post o apce (sob)"}


# ------------------------------------------------------------------ Storage

def bucket(name, public):
    r = requests.post(f"{SB}/storage/v1/bucket", headers={**H(), "Content-Type": "application/json"}, json={"id": name, "name": name, "public": public}, timeout=30)
    if r.status_code not in (200, 201) and "exists" not in r.text.lower() and r.status_code != 409:
        raise SystemExit(f"bucket {name}: {r.status_code} {r.text[:200]}")


def put(bucket_name, path, data, ctype):
    r = requests.post(f"{SB}/storage/v1/object/{bucket_name}/{path}", headers={**H(), "Content-Type": ctype, "x-upsert": "true"}, data=data, timeout=180)
    r.raise_for_status()
    return f"{SB}/storage/v1/object/public/{bucket_name}/{path}"


def get_state(pid):
    r = requests.get(f"{SB}/storage/v1/object/social-state/{pid}.json", headers=H(), timeout=30)
    return r.json() if r.status_code == 200 else None


def set_state(st):
    st["updated_at"] = dt.datetime.utcnow().isoformat() + "Z"
    put("social-state", f"{st['id']}.json", json.dumps(st, ensure_ascii=False, default=str).encode(), "application/json")
    act = active_ids()
    if st["id"] not in act:
        act.append(st["id"]); put("social-state", "active.json", json.dumps(act).encode(), "application/json")


def active_ids():
    """Posty w toku (od 20.12: podgląd dzień wcześniej, więc naraz mogą czekać dwa – jutrzejszy i dzisiejszy)."""
    r = requests.get(f"{SB}/storage/v1/object/social-state/active.json", headers=H(), timeout=30)
    if r.status_code == 200: return r.json()
    r = requests.get(f"{SB}/storage/v1/object/social-state/current.json", headers=H(), timeout=30)
    return [r.json()["id"]] if r.status_code == 200 else []


def upload_dir(man, out, folder):
    urls = {}
    def up(p):
        ct = "video/mp4" if p.endswith(".mp4") else "image/jpeg"
        return put("social", f"{folder}/{os.path.basename(p)}", open(p, "rb").read(), ct)
    for k, v in man["files"].items():
        urls[k] = [up(p) for p in v] if isinstance(v, list) else up(v)
    if os.path.exists(os.path.join(out, "reel_cover.jpg")):
        urls["reel_cover"] = up(os.path.join(out, "reel_cover.jpg"))
    return urls


# ------------------------------------------------------------------ mail

def token(pid):
    from digest import make_token
    return make_token(KEY, "sp", pid, days=4)


def hour_of(st):
    """Godzina publikacji: z konfiguracji serii (aktualna), inaczej zapisana w stanie, inaczej 17."""
    return P.SERIES.get(st.get("id"), {}).get("hour") or st.get("hour") or PUBLISH_FROM


def until(st):
    h = hour_of(st)
    return PUBLISH_UNTIL if h == PUBLISH_FROM else min(h + 3, 22)   # cron sprawdza do 21:45 ZEA


def pub_day(iso):
    d = P.d(iso); dni = ["pon", "wt", "śr", "czw", "pt", "sob", "niedz"]
    rel = {0: "dziś", 1: "jutro"}.get((d - P.uae_today()).days, "")
    return f"{rel} ({dni[d.weekday()]} {d.day}.{d.month:02d})".strip()


def tok_warn():
    left = token_days()
    if left is None or left > 14: return ""
    return (f'<p style="background:#fee2e2;padding:10px;border-radius:8px"><b>Token Meta wygasa za {left:.0f} dni.</b> '
            'Bartosz: wygeneruj nowy (Graph API Explorer → Extend Access Token) i podmień sekret META_TOKEN w GitHubie, '
            'inaczej posty przestaną wychodzić.</p>')


def mail(st, note="", tag=""):
    from digest import send
    import html as h
    t = token(st["id"]); u = st["urls"]
    imgs = "".join(f'<img src="{x}" width="190" style="border-radius:10px;margin:4px">' for x in u.get("carousel", []) + ([u["image"]] if u.get("image") else []))
    fmt_note = "Na Instagram: ROLKA (wideo z muzyką) z tą okładką, bez karuzeli." if st.get("format") == "reel" else {"text": "Na Instagram: karuzela z okładką-napisem.", "photo": "Na Instagram: karuzela z okładką-zdjęciem.", "reel": "Na Instagram: sama rolka (wideo), bez karuzeli."}.get(st.get("cover"), "")
    vids = (f"<p><b>{fmt_note}</b></p>" if fmt_note else "") + "".join(f'<p><a href="{u[k]}">▶ {lbl}</a></p>' for k, lbl in (("reel", "Rolka (Instagram/Facebook/TikTok)"),) if u.get(k))
    st_list = u.get("stories") or ([u["story"]] if u.get("story") else [])
    story = (f'<h3>Relacja – {len(st_list)} slajdów</h3><div>' + "".join(f'<img src="{x}" width="120" style="border-radius:8px;margin:3px">' for x in st_list) + "</div>") if st_list else ""
    items = "".join(f"<li>{h.escape(x['title'])} – {h.escape(x['where'])}, {h.escape(x['when'])} · {h.escape(x['price'] or '')} "
                    f"<a href='{h.escape(x['url'])}'>strona</a> <span style='color:#888'>({h.escape(x.get('check', ''))})</span></li>" for x in st["items"])
    cap = st["captions"]
    groups = "".join(f"<p><b>{k}</b><br><pre style='white-space:pre-wrap;font-family:inherit'>{h.escape(v)}</pre></p>" for k, v in (st.get("groups") or {}).items())
    btn = lambda a, lbl, c: f'<a href="{PAGE}?a={a}&t={t}" style="display:inline-block;padding:14px 22px;border-radius:12px;background:{c};color:#fff;text-decoration:none;font-weight:600;margin-right:8px">{lbl}</a>'  # noqa: E731
    body = f"""<div style="font-family:Arial,sans-serif;max-width:820px">
<h2>{tag + ' · ' if tag else ''}{P.SERIES.get(st['id'], {}).get('head') or KIND_PL.get(st['kind'], st['kind'])} · {pub_day(st['date'])} {hour_of(st)}:00 ZEA · wersja {st['version']}</h2>
{f'<p style="color:#b45309"><b>{h.escape(note)}</b></p>' if note else ''}
{tok_warn()}
<p>Publikacja <b>{pub_day(st['date'])} o {hour_of(st)}:00 ZEA</b> ({hour_of(st) - 3}:00 PL) na Instagramie i Facebooku – tylko po zatwierdzeniu. Zatwierdzić można do tego dnia do {until(st)}:00 ZEA (po {hour_of(st)}:00 → wychodzi od razu). Decyduje pierwszy klik (Bartosz albo Julka).</p>
<p>{btn('approve', '✅ Zatwierdź', '#16a34a')}{btn('reject', '✏️ Odrzuć / zmień', '#dc2626')}</p>
<div>{imgs}</div>{vids}{story}
<h3>Pozycje (sprawdzone u organizatora)</h3><ol>{items}</ol>
<h3>Podpis Instagram</h3><pre style="white-space:pre-wrap;font-family:inherit">{h.escape(cap.get('instagram', ''))}</pre>
<h3>Podpis Facebook</h3><pre style="white-space:pre-wrap;font-family:inherit">{h.escape(cap.get('facebook', ''))}</pre>
<h3>TikTok (wrzuca Bartosz)</h3><pre style="white-space:pre-wrap;font-family:inherit">{h.escape(cap.get('tiktok', ''))}</pre>
<p>Muzyka do rolki na Instagramie: {h.escape(st.get('music_title') or 'dobierana przy publikacji z biblioteki Instagrama')}</p>
<h3>Teksty do grup (wklejacie ręcznie)</h3>{groups}
</div>"""
    test = os.environ.get("SOCIAL_TEST") == "1"
    if test:   # 20.12: próby NIE wysyłają maili (Bartosz dostał 4) – podgląd tylko w Storage
        print("podgląd maila:", put("social", f"_test/{st['id']}-v{st['version']}.html", body.encode(), "text/html")); return
    os.environ["MAIL_TO"] = os.environ["MAIL_USER"] if test else (os.environ.get("SOCIAL_MAIL_TO") or os.environ.get("MAIL_TO", ""))
    send(("[PRÓBA] " if test else "") + f"OutToday {tag + ' ' if tag else ''}post do zatwierdzenia: {pub_day(st['date'])} {hour_of(st)}:00 ZEA · {P.SERIES.get(st['id'], {}).get('head') or KIND_PL.get(st['kind'], st['kind'])} · v{st['version']}", body, "Otwórz w widoku HTML, żeby zobaczyć podgląd i przyciski.")


# ------------------------------------------------------------------ budowa

def build(kind, today, exclude=None, version=1, pid=None, note=""):
    out = f"/tmp/social/{today.isoformat()}-{kind}-v{version}"
    me = pid or f"{today.isoformat()}-{kind}"
    avoid = []
    for i in active_ids():   # zdjęcia innych postów w toku – rotacja, żeby nie powtarzać dzień po dniu
        if i != me and not i.endswith("test"):
            o = get_state(i) or {}
            if o.get("status") in ("pending", "approved", "published", "publishing"): avoid += o.get("photos", [])
    covers = dict(kv.split("=", 1) for kv in os.environ.get("SOCIAL_COVERS", "").split(",") if "=" in kv)
    avoid += [c + ".jpg" for k, c in covers.items() if c != "text"]   # zdjęcia zarezerwowane na okładki serii – nie do pozycji
    os.environ["SOCIAL_AVOID"] = ",".join(avoid)
    aids = []
    for i in active_ids():   # pozycje innych postów w toku – żeby seria nie powtarzała wydarzeń
        if i != me and not i.endswith("test"):
            o = get_state(i) or {}
            if o.get("status") in ("pending", "approved", "publishing"): aids += [x["id"] for x in o.get("items", [])]
    os.environ["SOCIAL_AVOID_IDS"] = ",".join(aids); os.environ["SOCIAL_PID"] = me
    if exclude:
        st0 = json.load(open(P.STATE)) if os.path.exists(P.STATE) else {}
        st0.setdefault("used_ids", []).extend(exclude); os.makedirs(os.path.dirname(P.STATE), exist_ok=True)
        json.dump(st0, open(P.STATE, "w"))
    man = P.build(kind, today, out)
    if not man:
        print("Brak posta (za mało pewnych pozycji)."); return None
    pid = pid or f"{today.isoformat()}-{kind}" + ("test" if os.environ.get("SOCIAL_TEST") == "1" else "")
    bucket("social", True); bucket("social-state", False)
    urls = upload_dir(man, out, f"{pid}-v{version}-{secrets.token_hex(6)}")
    st = {"id": pid, "kind": kind, "date": today.isoformat(), "version": version, "status": "pending", "urls": urls,
          "items": man["items"], "captions": man["captions"], "groups": man.get("groups"), "color_index": man["color_index"], "cover": man.get("cover", "text"), "photos": man.get("photos", []), "variant": man.get("variant"),
          "hour": P.SERIES.get(pid, {}).get("hour", PUBLISH_FROM)}
    old = get_state(pid) if version > 1 else None
    if old and old.get("format"): st["format"] = old["format"]   # rolka zostaje rolką w nowej wersji
    set_state(st)
    if os.environ.get("SOCIAL_NOMAIL") != "1": mail(st, note)
    return st


def replace(day, kind):
    """Podmiana posta danego dnia na inny rodzaj (ta sama publikacja, nowa wersja, nowy mail)."""
    pid = os.environ.get("SOCIAL_PIDSEL") or next(i for i in active_ids() if i.startswith(day.isoformat()) and not i.endswith("test"))
    st = get_state(pid); os.environ["SOCIAL_COVER"] = os.environ.get("SOCIAL_COVER_SET") or st.get("cover") or "text"
    os.environ["SOCIAL_COLOR_SHIFT"] = "1" if day > P.uae_today() else "0"   # ten sam kolor co poprzednia wersja (czw = następny po środzie)
    build(kind, day, version=st["version"] + 1, pid=pid, note=f"Zmiana posta na: {KIND_PL.get(kind, kind)}")
    for k in ("SOCIAL_COVER", "SOCIAL_COLOR_SHIFT"): os.environ.pop(k, None)


def rephoto(day):
    """Ten sam post (te same pozycje), tylko zdjęcia bez powtórek – nowa wersja i mail."""
    pid = os.environ.get("SOCIAL_PIDSEL") or next(i for i in active_ids() if i.startswith(day.isoformat()) and not i.endswith("test"))
    st = get_state(pid)
    os.environ["SOCIAL_ONLY"] = ",".join(x["id"] for x in st["items"]); os.environ["SOCIAL_COVER"] = st.get("cover") or "text"
    os.environ["SOCIAL_COLOR_SHIFT"] = "1" if day > P.uae_today() else "0"
    build(st["kind"], day, version=st["version"] + 1, pid=pid, note="Poprawione zdjęcia: każde tylko raz w poście")
    for k in ("SOCIAL_ONLY", "SOCIAL_COVER", "SOCIAL_COLOR_SHIFT"): os.environ.pop(k, None)


def split(src_day):
    """Podział posta na dwa (Bartosz 22.12): pierwsza połowa pozycji zostaje w dniu src_day (nowa wersja), druga idzie dzień później."""
    pid = f"{src_day.isoformat()}-weekend"; st = get_state(pid)
    ids = [x["id"] for x in st["items"]]; h = (len(ids) + 1) // 2
    os.environ["SOCIAL_ONLY"] = ",".join(ids[:h]); os.environ["SOCIAL_COVER"] = "text"
    build(st["kind"], src_day, version=st["version"] + 1, pid=pid, note=f"Podział na 2 posty – część 1 (pozycje 1–{h}), publikacja {pub_day(src_day.isoformat())}")
    nxt = src_day + dt.timedelta(days=1)
    os.environ["SOCIAL_ONLY"] = ",".join(ids[h:]); os.environ["SOCIAL_COLOR_SHIFT"] = "1"; os.environ["SOCIAL_COVER"] = "photo"
    build(st["kind"], nxt, pid=f"{nxt.isoformat()}-{st['kind']}", note=f"Podział na 2 posty – część 2 (pozycje {h + 1}–{len(ids)}), publikacja {pub_day(nxt.isoformat())}")
    for k in ("SOCIAL_ONLY", "SOCIAL_COLOR_SHIFT", "SOCIAL_COVER"): os.environ.pop(k, None)


# ------------------------------------------------------------------ publikacja

def gpost(path, **data):
    r = requests.post(f"{G}/{path}", data={**data, "access_token": os.environ["META_TOKEN"].strip()}, timeout=120)
    j = r.json()
    if "error" in j: raise RuntimeError(f"{path}: {j['error'].get('message')}")
    return j


def gget(path, **params):
    j = requests.get(f"{G}/{path}", params={**params, "access_token": os.environ["META_TOKEN"].strip()}, timeout=60).json()
    if "error" in j: raise RuntimeError(f"{path}: {j['error'].get('message')}")
    return j


def wait_ready(cid, tries=40):
    for _ in range(tries):
        s = gget(cid, fields="status_code").get("status_code")
        if s == "FINISHED": return
        if s == "ERROR": raise RuntimeError(f"kontener {cid}: ERROR")
        time.sleep(10)
    raise RuntimeError(f"kontener {cid}: za długo")


def music(ig, kind):
    """Za każdym razem inny utwór (Bartosz 24.12: nie ciągle ta sama świąteczna muzyka) – pomijamy ostatnie 15 użytych."""
    qs = {"weekend": ["upbeat", "feel good", "summer pop"], "nye": ["party", "celebration", "dance"],
          "xmas": ["christmas", "holiday", "festive", "christmas jazz", "winter"], "free": ["happy", "acoustic"], "deals": ["chill", "lounge"], "app": ["summer", "upbeat"]}
    qs["mix"] = qs["fest"] = qs["xmas"]
    st0 = json.load(open(P.STATE)) if os.path.exists(P.STATE) else {}
    recent = st0.get("recent_music", [])
    try:
        cand = []
        for q in random.sample(qs.get(kind, ["upbeat"]), len(qs.get(kind, ["upbeat"]))):
            for a in gget("ig_audio", audio_type="music", user_id=ig, search_query=q).get("audio") or []:
                t = f"{a.get('title')} – {a.get('display_artist')}"
                if a.get("audio_id") and t not in recent and all(t != c[1] for c in cand): cand.append((a["audio_id"], t))
            if len(cand) >= 5: break
        if not cand: return None, None
        a = random.choice(cand[:8])
        st0["recent_music"] = (recent + [a[1]])[-15:]; os.makedirs(os.path.dirname(P.STATE), exist_ok=True); json.dump(st0, open(P.STATE, "w"), indent=1)
        return a
    except Exception as e:
        print("muzyka: brak", e); return None, None


def ids():
    """IG_USER_ID i FB_PAGE_ID – z sekretów albo z tokenu (strona OutToday połączona z kontem Instagram)."""
    ig, page = os.environ.get("IG_USER_ID", "").strip(), os.environ.get("FB_PAGE_ID", "").strip()
    if not ig or not page:
        for a in gget("me/accounts", fields="id,name,instagram_business_account").get("data", []):
            if a.get("instagram_business_account") and ("outtoday" in a.get("name", "").lower() or not page):
                page, ig = page or a["id"], ig or a["instagram_business_account"]["id"]
        os.environ["IG_USER_ID"], os.environ["FB_PAGE_ID"] = ig, page
    return ig, page


def token_days():
    """Ile dni zostało do wygaśnięcia META_TOKEN (None = nie wiadomo / bezterminowy)."""
    try:
        t = os.environ["META_TOKEN"].strip()
        d = gget("debug_token", input_token=t).get("data", {})
        exp = d.get("data_access_expires_at") if not d.get("expires_at") else min(d["expires_at"], d.get("data_access_expires_at") or d["expires_at"])
        return None if not exp else round((exp - time.time()) / 86400, 1)
    except Exception as e:
        print("token: nie udało się sprawdzić", e); return None


def meta_check():
    print("token ważny jeszcze dni:", token_days())
    try:
        dd = gget("debug_token", input_token=os.environ["META_TOKEN"].strip()).get("data", {})
        print("token:", {k: dd.get(k) for k in ("type", "is_valid", "expires_at", "data_access_expires_at", "issued_at")}, "teraz:", int(time.time()))
    except Exception as e:
        print("token: debug błąd", e)
    try: print("aplikacja:", gget("app", fields="id,name,link"))
    except Exception as e: print("aplikacja: błąd", e)
    try: print("użytkownik:", gget("me", fields="id,name"))
    except Exception as e: print("użytkownik: błąd", e)
    perms = {p["permission"]: p["status"] for p in gget("me/permissions").get("data", [])}
    need = ["instagram_basic", "instagram_content_publish", "pages_show_list", "pages_read_engagement", "pages_manage_posts"]
    print("uprawnienia:", {k: perms.get(k, "BRAK") for k in need})
    try: print("konta:", ids())
    except Exception as e: print("konta: błąd", e)
    return all(perms.get(k) == "granted" for k in need)


def publish(st):
    ig = ids()[0]; u = dict(st["urls"]); cap = st["captions"]; res = {}
    fmt = st.get("cover")   # na zmianę: text / photo → karuzela, reel → sama rolka (Bartosz 22.12)
    if st.get("format") == "reel":   # rolka z okładką posta (napis albo zdjęcie) – Bartosz 23.12: rolki na przemian z karuzelami
        u["reel_cover"] = (u.get("carousel") or [u.get("reel_cover")])[0]; u.pop("carousel", None)
    elif fmt == "reel": u.pop("carousel", None)
    elif fmt in ("text", "photo", "framephoto", "custom"): u.pop("reel", None)
    if u.get("carousel"):
        kids = [gpost(f"{ig}/media", image_url=x, is_carousel_item="true")["id"] for x in u["carousel"]]
        cid = gpost(f"{ig}/media", media_type="CAROUSEL", children=",".join(kids), caption=cap["instagram"])["id"]
        wait_ready(cid); res["ig_carousel"] = gpost(f"{ig}/media_publish", creation_id=cid)["id"]
    if u.get("image") and not u.get("carousel"):
        cid = gpost(f"{ig}/media", image_url=u["image"], caption=cap["instagram"])["id"]; wait_ready(cid)
        res["ig_image"] = gpost(f"{ig}/media_publish", creation_id=cid)["id"]
    if u.get("reel"):
        aid, title = music(ig, st["kind"])
        extra = {"audio_configuration": json.dumps({"audio_id": aid, "audio_volume": 80})} if aid else {}
        cid = gpost(f"{ig}/media", media_type="REELS", video_url=u["reel"], caption=cap["instagram"], share_to_feed="true",
                    **({"cover_url": u["reel_cover"]} if u.get("reel_cover") else {}), **extra)["id"]
        wait_ready(cid); res["ig_reel"] = gpost(f"{ig}/media_publish", creation_id=cid)["id"]; res["music"] = title
    for i, su in enumerate(u.get("stories") or ([u["story"]] if u.get("story") else [])):   # slajdy po kolei
        try:
            cid = gpost(f"{ig}/media", media_type="STORIES", image_url=su)["id"]; wait_ready(cid)
            res.setdefault("ig_stories", []).append(gpost(f"{ig}/media_publish", creation_id=cid)["id"])
        except Exception as e:
            res.setdefault("ig_story_errors", []).append(f"{i + 1}: {str(e)[:150]}")
    return res


def fb_check_or_post(st):
    """10 min po Instagramie: jeśli post nie przyszedł sam na Facebooka (Accounts Center), publikujemy go sami."""
    page = ids()[1]
    if not page: return {"fb": "brak strony FB"}
    since = int(time.time()) - 3600
    feed = gget(f"{page}/feed", fields="id,created_time,message", since=since).get("data", [])
    head = (st["captions"].get("instagram") or "")[:40]
    if any((p.get("message") or "")[:40] == head for p in feed):
        return {"fb": "przyszedł sam z Instagrama"}
    ptok = gget(page, fields="access_token")["access_token"]
    u = st["urls"]; media = []
    if st.get("cover") == "reel" or st.get("format") == "reel" or (u.get("reel") and not u.get("carousel")):
        r = requests.post(f"{G}/{page}/videos", data={"file_url": u["reel"], "description": st["captions"]["facebook"], "access_token": ptok}, timeout=300).json()
        return {"fb": r.get("id") or r.get("error", {}).get("message")}
    for x in (u.get("carousel") or ([u["image"]] if u.get("image") else [])):
        r = requests.post(f"{G}/{page}/photos", data={"url": x, "published": "false", "access_token": ptok}, timeout=120).json()
        if "id" in r: media.append({"media_fbid": r["id"]})
    data = {"message": st["captions"]["facebook"], "access_token": ptok}
    for i, m in enumerate(media): data[f"attached_media[{i}]"] = json.dumps(m)
    r = requests.post(f"{G}/{page}/feed", data=data, timeout=120).json()
    return {"fb": r.get("id") or r.get("error", {}).get("message")}


# ------------------------------------------------------------------ poll

def uae_now():
    return dt.datetime.utcnow() + dt.timedelta(hours=4)


def poll():
    # w kolejności publikacji (gdy dwa posty czekają naraz, wcześniejszy wychodzi pierwszy – układ kolorów na profilu)
    act = sorted(active_ids(), key=lambda i: (lambda x: (x.get("date", ""), hour_of(x) if x else 0))(get_state(i) or {})); keep = []
    for pid in act:
        st = get_state(pid)
        if st and handle(st): keep.append(pid)
    if keep != act:
        put("social-state", "active.json", json.dumps(keep).encode(), "application/json")
    if not act: print("brak postów w toku")


def handle(st):
    """Jeden post. Zwraca True, jeśli post jest nadal w toku."""
    now = uae_now(); today = now.date().isoformat()
    print(st["id"], "stan:", st["status"], "v", st["version"])
    if st["id"].endswith("test"):
        return False   # próby nigdy nie wychodzą
    if st["status"] == "rejected" and st.get("note") and not st.get("rebuilt") and today <= st["date"]:
        idx = [int(x) for x in __import__("re").findall(r"\b([1-9])\b", st["note"])]
        excl = [st["items"][i - 1]["id"] for i in idx if 0 < i <= len(st["items"])] or [x["id"] for x in st["items"][:1]]
        st["rebuilt"] = True; set_state(st)
        build(st["kind"], P.d(st["date"]), exclude=excl, version=st["version"] + 1, pid=st["id"], note=f"Nowa wersja po uwadze: „{st['note']}”")
        return True
    if st["status"] == "approved" and today == st["date"] and hour_of(st) <= now.hour < until(st):
        s_prev = json.load(open(P.STATE)) if os.path.exists(P.STATE) else {}
        if st["items"] and all(x["id"] in s_prev.get("used_ids", []) for x in st["items"]):   # bezpiecznik: te pozycje już raz wyszły
            st["status"] = "published"; set_state(st); print("BEZPIECZNIK: post już był opublikowany – nie publikuję drugi raz", st["id"]); return True
        st["status"] = "publishing"; set_state(st)
        try:
            res = publish(st); st["status"] = "published"; st["result"] = res
        except Exception as e:
            st["status"] = "error"; st["error"] = str(e)[:300]
        set_state(st)
        s0 = json.load(open(P.STATE)) if os.path.exists(P.STATE) else {}
        s0["next_color"] = (st.get("color_index", 0) + 1) % 5
        if st["kind"] != "app":
            order = ["text", "photo", "reel"]; cur = st.get("cover", "text")
            s0["next_format"] = order[(order.index(cur) + 1) % 3] if cur in order else "text"
        s0.setdefault("used_ids", []).extend(x["id"] for x in st["items"]); s0["used_ids"] = s0["used_ids"][-120:]
        s0.setdefault("recent_photos", []).extend(st.get("photos", [])); s0["recent_photos"] = s0["recent_photos"][-80:]   # rotacja zdjęć
        json.dump(s0, open(P.STATE, "w"), indent=1)
        print("publikacja:", st.get("result") or st.get("error"))
        return st["status"] == "published"
    if st["status"] == "published":
        if st.get("fb_done"): return False
        pub = dt.datetime.fromisoformat(st["updated_at"].rstrip("Z"))
        if dt.datetime.utcnow() - pub >= dt.timedelta(minutes=10):
            try: st["fb"] = fb_check_or_post(st)
            except Exception as e: st["fb"] = {"error": str(e)[:200]}
            st["fb_done"] = True; set_state(st); print("facebook:", st["fb"])
            return False
        return True
    if st["status"] in ("pending", "approved", "rejected") and (today > st["date"] or (today == st["date"] and now.hour >= until(st))):
        st["status"] = "expired"; set_state(st); print("bez zatwierdzenia do 21:00 – post nie wychodzi"); return False
    return st["status"] in ("pending", "approved", "rejected", "publishing")


def do_grid():
    """Podgląd siatki profilu: okładki postów w toku w kolejności publikacji (najnowszy u góry z lewej)."""
    from PIL import Image
    import io
    sts = [get_state(i) for i in active_ids() if not i.endswith("test")]
    sts = sorted([x for x in sts if x and x.get("status") in ("pending", "approved", "published")], key=lambda x: (x["date"], x.get("hour", 17)))
    tiles = []
    for x in sts:
        u = x["urls"].get("reel_cover") if x.get("cover") == "reel" else (x["urls"].get("carousel") or [None])[0]
        if u: tiles.append((x, Image.open(io.BytesIO(requests.get(u, timeout=60).content)).convert("RGB").resize((360, 480))))
        print(x["id"], x["date"], x.get("hour"), x.get("cover"), x["status"], u)
    tiles = tiles[::-1]; rows = (len(tiles) + 2) // 3
    g = Image.new("RGB", (3 * 360 + 8, rows * 480 + 4 * (rows - 1)), "white")
    for k, (_, im) in enumerate(tiles): g.paste(im, ((k % 3) * 364, (k // 3) * 484))
    b = io.BytesIO(); g.save(b, "JPEG", quality=88)
    name = f"_grid/grid-{secrets.token_hex(6)}.jpg"; bucket("social", True); put("social", name, b.getvalue(), "image/jpeg")
    print("SIATKA:", f"{SB}/storage/v1/object/public/social/{name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "poll", "meta-check", "split", "replace", "rephoto", "music-check", "grid", "resend", "recover", "setformat", "status", "same", "setstatus", "reelfile"]); ap.add_argument("--kind", default="auto"); ap.add_argument("--date")
    a = ap.parse_args()
    # build: od 20.12 podgląd idzie DZIEŃ WCZEŚNIEJ (decyzja Bartosza) – budujemy post na jutro; --date = dzień publikacji
    today = P.d(a.date) if a.date else (P.uae_today() + dt.timedelta(days=1) if a.mode == "build" else P.uae_today())
    START = P.d(os.environ.get("SOCIAL_START", "2026-12-24"))   # start ustalony z Bartoszem: czw 24.12.2026 (zmiana 20.12 z 31.12)
    if a.mode == "build" and a.kind == "auto" and today < START and os.environ.get("SOCIAL_TEST") != "1":
        print(f"Przed startem ({START}) – bez posta."); sys.exit(0)
    if a.mode == "build":
        ser = [k for k in P.SERIES if k.startswith(today.isoformat())] if a.kind in ("auto", "series") else []
        for k in ser:   # świąteczna seria – 3 posty na dzień
            if k in active_ids(): print(k, "już jest"); continue
            build("fest", today, pid=k)
        kind = P.due_kind(today) if a.kind == "auto" else (None if a.kind == "series" else a.kind)
        if kind and any(i.startswith(today.isoformat()) and i.endswith(kind) for i in active_ids()): kind = None   # już jest
        if not kind and not ser: print(f"{today}: nie ma posta."); sys.exit(0)
        if kind: build(kind, today)
    elif a.mode == "reelfile":   # SOCIAL_SAME="pid=kolor": tylko plik rolki (np. na TikToka) z tych samych pozycji i zdjęć; stan posta bez zmian
        for kv in os.environ.get("SOCIAL_SAME", "").split(","):
            pid, tile = kv.split("=", 1); x = get_state(pid); ph = x.get("photos", []); n = len(x["items"])
            over = [f"{it['id']}={p.rsplit('.', 1)[0]}" for it, p in zip(x["items"], ph)]
            if x.get("cover") == "framephoto" and len(ph) > n: over.append(f"cover={ph[n].rsplit('.', 1)[0]}")
            os.environ.update(SOCIAL_PHOTOS=",".join(over), SOCIAL_ONLY=",".join(i["id"] for i in x["items"]), SOCIAL_COVER=x.get("cover") or "text", SOCIAL_TILE=tile,
                              SOCIAL_PID=pid, SOCIAL_AVOID="", SOCIAL_AVOID_IDS="")
            P.SERIES.get(pid, {}).pop("tile", None); P.SERIES.get(pid, {}).pop("fmt", None)
            out = f"/tmp/social/reelfile-{pid}"; man = P.build(x["kind"], P.d(x["date"]), out)
            if not man:   # pozycje zniknęły z danych – rolka prosto ze stanu posta (te same teksty i zdjęcia, okładka z opublikowanego posta)
                import sr, io
                from PIL import Image
                os.makedirs(out, exist_ok=True); its = []
                for k, (it, p) in enumerate(zip(x["items"], ph)):
                    dst = os.path.join(out, f"hi_{k}.jpg"); sr.upscale(P.hires(os.path.join(P.PHOTOS, p)), dst)
                    its.append((dst, it.get("cat_label") or R.CAT_LABEL.get(it.get("cat"), it.get("cat", "")), it["title"], it.get("when"), it.get("where"), it.get("price")))
                cu = (x["urls"].get("carousel") or [None])[0] or x["urls"].get("reel_cover"); ci = None
                if cu and x.get("cover") in ("framephoto", "photo", "custom"):
                    ci = os.path.join(out, "cover_src.jpg"); open(ci, "wb").write(requests.get(cu, timeout=60).content)
                R.reel((tile, "", [""], ""), its, os.path.join(out, "reel.mp4"), os.path.join(out, "reel_cover.jpg"), intro_img=ci)
                print("ze stanu", pid)
            name = f"_tiktok/{pid}-{secrets.token_hex(4)}.mp4"; bucket("social", True)
            put("social", name, open(os.path.join(out, "reel.mp4"), "rb").read(), "video/mp4")
            print("ROLKA", pid, f"/storage/v1/object/public/social/{name}", "TIKTOK", ((x.get("captions") or {}).get("tiktok") or "").replace("\n", " "))
    elif a.mode == "setstatus":   # SOCIAL_STATUS="pid=published" – naprawa stanu
        for kv in os.environ.get("SOCIAL_STATUS", "").split(","):
            if "=" not in kv: continue
            pid, v = kv.split("=", 1); x = get_state(pid)
            if x: x["status"] = v; set_state(x); print("stan", pid, v)
    elif a.mode == "status":   # tylko odczyt
        for i in active_ids():
            x = get_state(i) or {}
            print("STAN", i, x.get("date"), hour_of(x) if x else "", x.get("status"), "v", x.get("version"), x.get("format") or x.get("cover"), x.get("decided_by") or "", "REEL", (x.get("urls") or {}).get("reel"), "TIKTOK", ((x.get("captions") or {}).get("tiktok") or "").replace("\n", " ")[:300])
    elif a.mode == "setformat":   # SOCIAL_FORMATS="pid=reel,pid=carousel" – tylko zmiana formatu w stanie, bez przebudowy i maili
        for kv in os.environ.get("SOCIAL_FORMATS", "").split(","):
            if "=" not in kv: continue
            pid, f = kv.split("=", 1); x = get_state(pid)
            if x: x["format"] = f; set_state(x); print("format", pid, f)
        for i in active_ids():   # godziny publikacji w stanie = konfiguracja serii (strona zatwierdzania je pokazuje)
            x = get_state(i)
            if x and x.get("status") in ("pending", "approved") and x.get("hour") != hour_of(x):
                x["hour"] = hour_of(x); set_state(x); print("godzina", i, x["hour"])
    elif a.mode == "resend":   # ponowne maile wszystkich postów w toku, ponumerowane w kolejności publikacji
        sts = [get_state(i) for i in active_ids() if not i.endswith("test")]
        sts = sorted([x for x in sts if x and x.get("status") in ("pending", "approved")], key=lambda x: (x["date"], x.get("hour", 17)))
        for k, x in enumerate(sts, 1):
            mail(x, "Ponownie wysłane – zatwierdzajcie z tego maila.", tag=f"{k}/{len(sts)}"); print("wysłany", k, x["id"])
    elif a.mode == "recover":   # wszystkie posty w toku na nowo (te same pozycje), okładka ze zdjęciem w ramce, kolory na przemian, BEZ maili
        sts = [get_state(i) for i in active_ids() if not i.endswith("test")]
        sts = sorted([x for x in sts if x and x.get("status") in ("pending", "approved")], key=lambda x: (x["date"], x.get("hour") or 17))
        os.environ["SOCIAL_NOMAIL"] = "1"
        only_p = [p for p in os.environ.get("SOCIAL_RECOVER_ONLY", "").split(",") if p]
        for k, x in enumerate(sts):
            if only_p and x["id"] not in only_p: continue   # tylko wybrane posty (kolor wg pozycji w kolejności)
            cv = dict(kv.split("=", 1) for kv in os.environ.get("SOCIAL_COVERS", "").split(",") if "=" in kv).get(x["id"])
            os.environ["SOCIAL_PHOTOS"] = f"cover={cv}" if cv and cv != "text" else ""
            os.environ.update(SOCIAL_ONLY=",".join(i["id"] for i in x["items"]), SOCIAL_COVER="text" if cv == "text" else "framephoto",
                              SOCIAL_TILE="xgreen" if k % 2 == 0 else "xred", SOCIAL_PIDSEL=x["id"])
            P.SERIES.get(x["id"], {}).pop("tile", None); P.SERIES.get(x["id"], {}).pop("fmt", None)
            build(x["kind"], P.d(x["date"]), version=x["version"] + 1, pid=x["id"]); print("przebudowany", k + 1, x["id"])
        os.environ.pop("SOCIAL_NOMAIL")
        do_grid()
    elif a.mode == "same":   # SOCIAL_SAME="pid=xred,pid=xgreen": ta sama treść, zdjęcia, opis i zatwierdzenie – tylko nowy wygląd (Bartosz 23.12: bez złotej ramki)
        os.environ.update(SOCIAL_NOMAIL="1", SOCIAL_KEEP="1")
        for kv in os.environ.get("SOCIAL_SAME", "").split(","):
            pid, tile = kv.split("=", 1); x = get_state(pid); ph = list(x.get("photos", [])); n = len(x["items"])
            cov = x.get("cover") or "text"; swap = {}
            if "+" in tile:   # "xgreen+3=xmas-114+0=xmas-9": inne zdjęcie dla pozycji (Bartosz 24.12 – bez powtórek)
                tile, *sw = tile.split("+"); swap = {int(k): v + ".jpg" for k, v in (q.split("=", 1) for q in sw)}
            if ":" in tile:
                tile, cov, cph = tile.split(":", 2)
                if cov == "custom": os.environ["SOCIAL_COVER_IMG"] = cph; ph = ph[:n]   # cph = ścieżka grafiki w bot/social
                else: ph = ph[:n] + [cph + ".jpg"]   # "xgreen:framephoto:xmas-106" – nowa okładka ze zdjęciem (Bartosz 24.12)
            for k, v in swap.items(): ph[k] = v
            over = [f"{it['id']}={p.rsplit('.', 1)[0]}" for it, p in zip(x["items"], ph)]
            if cov == "framephoto": over.append(f"cover={ph[n].rsplit('.', 1)[0]}")
            os.environ.update(SOCIAL_PHOTOS=",".join(over), SOCIAL_ONLY=",".join(i["id"] for i in x["items"]), SOCIAL_COVER=cov, SOCIAL_TILE=tile)
            P.SERIES.get(pid, {}).pop("tile", None); P.SERIES.get(pid, {}).pop("fmt", None)
            y = build(x["kind"], P.d(x["date"]), version=x["version"] + 1, pid=pid)
            if not y or [i["id"] for i in y["items"]] != [i["id"] for i in x["items"]] or (y.get("photos") or [])[:n] != ph[:n]:
                set_state(x); print("RÓŻNICA – zostaje stara wersja", pid); continue
            y.update(captions=x["captions"], groups=x.get("groups"), color_index=x.get("color_index", 0), decided_by=x.get("decided_by"),
                     status=x["status"])   # opublikowany zostaje opublikowany (inaczej poll wrzuciłby go drugi raz)
            if x.get("result"): y["result"] = x["result"]
            if x.get("format"): y["format"] = x["format"]
            if os.environ.get("SOCIAL_DRY") == "1":   # tylko pliki (np. kafelki na TikToka), stan posta bez zmian
                print("KAFELKI", pid, " ".join(y["urls"].get("carousel") or [])); continue
            set_state(y); print("GOTOWE", pid, "v", y["version"], y["status"], y.get("format"), y["cover"])
        do_grid()
    elif a.mode == "grid":
        do_grid()
    elif a.mode == "music-check":   # tylko odczyt: co zwraca biblioteka muzyki Instagrama
        ig = ids()[0]
        for q in ("christmas", "upbeat", "chill", "happy", "party"):
            try:
                j = gget("ig_audio", audio_type="music", user_id=ig, search_query=q)
                print(q, "->", [f"{a.get('title')} – {a.get('display_artist')}" for a in (j.get("audio") or [])[:5]])
            except Exception as e:
                print(q, "BŁĄD", str(e)[:300])
    elif a.mode == "rephoto":
        rephoto(P.d(a.date))
    elif a.mode == "replace":
        replace(P.d(a.date), a.kind)
    elif a.mode == "split":
        split(P.d(a.date))
    elif a.mode == "meta-check":
        sys.exit(0 if meta_check() else 1)
    else:
        poll()
