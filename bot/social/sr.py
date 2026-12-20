"""Wyostrzanie zdjęć x4 (Real-ESRGAN x4plus, CPU). Stała reguła Bartosza 20.12.2026: żadnych zdjęć rozciąganych z 600 px.
Wagi: https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth (pobierane raz, cache w /tmp)."""
import os, urllib.request
import numpy as np, cv2, torch, torch.nn as nn, torch.nn.functional as F

W_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
W_PATH = os.environ.get("ESRGAN_WEIGHTS", "/tmp/RealESRGAN_x4plus.pth")


class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1); s.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1)
        s.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1); s.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)

    def forward(s, x):
        x1 = s.l(s.conv1(x)); x2 = s.l(s.conv2(torch.cat((x, x1), 1))); x3 = s.l(s.conv3(torch.cat((x, x1, x2), 1)))
        x4 = s.l(s.conv4(torch.cat((x, x1, x2, x3), 1))); x5 = s.conv5(torch.cat((x, x1, x2, x3, x4), 1))
        return x5 * 0.2 + x


class RRDB(nn.Module):
    def __init__(s, nf=64):
        super().__init__(); s.rdb1 = RDB(nf); s.rdb2 = RDB(nf); s.rdb3 = RDB(nf)

    def forward(s, x):
        return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x


class Net(nn.Module):
    def __init__(s, nf=64, nb=23):
        super().__init__()
        s.conv_first = nn.Conv2d(3, nf, 3, 1, 1); s.body = nn.Sequential(*[RRDB(nf) for _ in range(nb)])
        s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_last = nn.Conv2d(nf, 3, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)

    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = s.l(s.conv_up1(F.interpolate(f, scale_factor=2, mode="nearest")))
        f = s.l(s.conv_up2(F.interpolate(f, scale_factor=2, mode="nearest")))
        return s.conv_last(s.l(s.conv_hr(f)))


_M = None


def model():
    global _M
    if _M is None:
        if not os.path.exists(W_PATH):
            urllib.request.urlretrieve(W_URL, W_PATH)
        torch.set_num_threads(max(1, os.cpu_count() or 2))
        m = Net(); sd = torch.load(W_PATH, map_location="cpu"); m.load_state_dict(sd.get("params_ema", sd)); m.eval(); _M = m
    return _M


def upscale(src: str, dst: str, tile: int = 200) -> str:
    """x4; pliki już duże (krótszy bok ≥ 1440 px) tylko kopiuje."""
    img = cv2.imread(src)
    h, w = img.shape[:2]
    if min(h, w) >= 1440:
        cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, 95]); return dst
    m = model()
    x = img[:, :, ::-1].astype(np.float32) / 255
    t = torch.from_numpy(x.copy()).permute(2, 0, 1)[None]
    o = torch.zeros(1, 3, h * 4, w * 4); pad = 10
    with torch.no_grad():
        for y in range(0, h, tile):
            for xx in range(0, w, tile):
                y0, x0 = max(0, y - pad), max(0, xx - pad); y1, x1 = min(h, y + tile + pad), min(w, xx + tile + pad)
                r = m(t[:, :, y0:y1, x0:x1]); oy, ox = (y - y0) * 4, (xx - x0) * 4
                th, tw = min(tile, h - y) * 4, min(tile, w - xx) * 4
                o[:, :, y * 4:y * 4 + th, xx * 4:xx * 4 + tw] = r[:, :, oy:oy + th, ox:ox + tw]
    out = (o[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype(np.uint8)[:, :, ::-1]
    cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return dst


def sharpness(path: str) -> float:
    """Ostrość (wariancja Laplasjanu) po zmniejszeniu do 1080 px szerokości."""
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    k = 1080 / g.shape[1]
    g = cv2.resize(g, (1080, int(g.shape[0] * k)), interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())
