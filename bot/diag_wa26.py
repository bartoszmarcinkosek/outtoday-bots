"""Pinezka toru wielbłądów i slajdy posta CLAW (tylko odczyt, bez AI)."""
import base64, io, os, re, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from instagram import G, ig_user_id  # noqa: E402
tok = os.environ["IG_ACCESS_TOKEN"]; ig = ig_user_id(tok)
r = requests.get("https://maps.app.goo.gl/wC524wi18xTAJw417", timeout=30, headers={"User-Agent": "Mozilla/5.0"})
print("MAP|", r.url[:300], re.findall(r"@?(2[45]\.\d{4,}),(5[56]\.\d{4,})", r.url + r.text)[:3], re.findall(r"!3d(2\d\.\d+)!4d(5\d\.\d+)", r.url + r.text)[:3])
j = requests.get(f"{G}/{ig}", params={"fields": "business_discovery.username(clawbbqrak){media.limit(12){permalink,media_type,media_url,children{media_url,media_type}}}", "access_token": tok}, timeout=40).json()
from PIL import Image
for m in (j.get("business_discovery", {}).get("media") or {}).get("data", []):
    if "DhVZ_Ock4u7" in m["permalink"]:
        us = [c.get("media_url") for c in (m.get("children") or {}).get("data", []) if c.get("media_type") == "IMAGE"] or [m.get("media_url")]
        print("IMGN|", len(us), m["media_type"])
        for i, u in enumerate([u for u in us if u][:5]):
            im = Image.open(io.BytesIO(requests.get(u, timeout=40).content)).convert("RGB"); im.thumbnail((620, 780)); o = io.BytesIO(); im.save(o, "JPEG", quality=55)
            s = base64.b64encode(o.getvalue()).decode()
            for k in range(0, len(s), 8000): print(f"IMG|{i}|{s[k:k+8000]}|")
print(str(j)[:200] if "error" in j else ""); print("CLAW-KONIEC")
