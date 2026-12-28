"""Draws assets/banner-{dark,light}.svg: a turning MO monogram next to a gamepad
ray-marched into ASCII. Usage: python tools/banner.py path/to/JetBrainsMono-Bold.woff2"""
import base64, io, math, os, sys
import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
N, SECS = 36, 5.4                      # frames, seconds per loop
COLS, ROWS, CW, LH, FS = 108, 39, 4.5, 7.2, 7.5
RAMP = " .,:;i1tfLCG08@"

# ---------- gamepad: a signed distance field, marched once per half-cell ----------
V = lambda *a: np.array(a, float)
length = lambda p: np.sqrt((p * p).sum(-1))
def box(p, c, b, r):
    q = np.abs(p - V(*c)) - (V(*b) - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def capsule(p, a, b, ra, rb):
    a, b = V(*a), V(*b); ba = b - a
    h = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1)
    return length(p - a - h[..., None] * ba) - (ra + (rb - ra) * h)
def cyl(p, c, r, h, e=.03):
    q = p - V(*c)
    dx, dz = np.hypot(q[..., 0], q[..., 1]) - r + e, np.abs(q[..., 2]) - h + e
    return np.minimum(np.maximum(dx, dz), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) - e
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)
def body(p):
    d = box(p, (0, .12, 0), (1.45, .56, .27), .25)
    for s in (-1, 1):
        d = smin(d, capsule(p, (s*1.32, .1, 0), (s*1.72, -1.0, -.12), .5, .29), .22)
        d = np.minimum(d, box(p, (s*1.12, .72, -.1), (.42, .13, .2), .1))
        d = np.maximum(d, -cyl(p, (s*.56, -.3, .36), .37, .16))
        d = np.minimum(d, cyl(p, (s*.56, -.3, .3), .14, .22))
        d = np.minimum(d, cyl(p, (s*.56, -.3, .52), .27, .07))
    d = np.minimum(d, box(p, (-1.2, .26, .3), (.3, .1, .13), .03))
    d = np.minimum(d, box(p, (-1.2, .26, .3), (.1, .3, .13), .03))
    for s in (-1, 1):
        d = np.minimum(d, box(p, (s*.3, .38, .27), (.11, .045, .07), .03))
    return d
def lit(p):
    d = cyl(p, (0, .3, .27), .1, .07)
    for x, y in ((0, .24), (0, -.24), (.24, 0), (-.24, 0)):
        d = np.minimum(d, cyl(p, (1.2 + x, .26 + y, .3), .115, .15))
    return d
scene = lambda p: np.minimum(body(p), lit(p))

def rot(yaw, pitch, roll):
    cy, sy, cx, sx, cz, sz = (f(a) for a in (yaw, pitch, roll) for f in (math.cos, math.sin))
    return (np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]) @ np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
            @ np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]))
def march(R, ss=2):
    x = ((np.arange(COLS*ss) + .5) / (COLS*ss) - .5) * COLS * CW
    y = (.5 - (np.arange(ROWS*ss) + .5) / (ROWS*ss)) * ROWS * LH
    X, Y = np.meshgrid(x / 107, y / 107 - .12)
    d = np.stack([X, Y, np.full_like(X, -7.)], -1); d /= length(d)[..., None]
    o, d = V(0, 0, 7) @ R, d @ R
    t = np.full(X.shape, 4.6)
    for _ in range(46):
        t += np.where(t < 10, scene(o + d * t[..., None]) * .9, 0)
    p = o + d * t[..., None]; hit = t < 9.5
    e = .004; n = np.stack([scene(p + V(*(e*(i == k) for i in range(3)))) -
                            scene(p - V(*(e*(i == k) for i in range(3)))) for k in range(3)], -1)
    n /= length(n)[..., None] + 1e-9
    L = V(-.55, .8, .75); L = (L / length(L)) @ R
    view = -(n * d).sum(-1)
    H = L - d; H /= length(H)[..., None]
    ao = np.clip(scene(p + n * .2) / .2, 0, 1)
    lum = (.06 + .74 * np.clip(n @ L, 0, 1)**1.7) * (.15 + .85 * ao**1.5) + .5 * np.clip((n * H).sum(-1), 0, 1)**26 + .28 * (1 - np.clip(view, 0, 1))**2.5
    red = lambda a: a.reshape(ROWS, ss, COLS, ss).mean((1, 3))
    h = red(hit * 1.)
    return red(lum * hit) / np.maximum(h, 1e-6), h, red((hit & (lit(p) < body(p))) * 1.) > .45

esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
def ascii_frame(lum, cov, acc, light):
    v = np.clip((1.04 - lum) if light else (lum * 1.12 + .05), 0, 1)
    idx = np.clip((v * (len(RAMP) - 1)).round().astype(int), 1, len(RAMP) - 1)
    idx[cov < .4] = 0
    out = ["", ""]
    for layer in (0, 1):
        for r in range(ROWS):
            s = "".join(("@" if layer else RAMP[idx[r, c]]) if acc[r, c] == layer and cov[r, c] >= .4 else " " for c in range(COLS)).rstrip()
            k = len(s) - len(s.lstrip())
            if s: out[layer] += f'<tspan x="{k*CW:g}" y="{r*LH+6:g}">{esc(s[k:])}</tspan>'
    return out

# ---------- monogram: points sampled on an extruded MO ----------
M = [(48,37),(84,37),(119,128),(155,37),(190,37),(190,70),(103,222),(118,187),(108,187),(77,95),(77,188),(48,188)]
O = [(217,38),(203,67),(237,67),(247,72),(251,82),(251,207),(247,217),(237,222),(161,222),(151,217),(147,207),(147,165)]
H = [(194,95),(221,95),(221,195),(177,195),(177,126)]
def inside(pts, x, y):
    r = np.zeros(x.shape, bool)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        r ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1)
    return r
def cloud():
    rng = np.random.default_rng(8)
    g = 5.6; gx, gy = np.meshgrid(np.arange(46, 254, g), np.arange(36, 224, g))
    x, y = (a.ravel() + rng.uniform(-1.3, 1.3, a.size) for a in (gx, gy))
    k = inside(M, x, y) | (inside(O, x, y) & ~inside(H, x, y))
    pts = [np.stack([x[k], y[k], np.full(k.sum(), 16.)], 1)]
    for poly in (M, O, H):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            m = max(1, int(math.dist(a, b) / 5))
            t = (np.arange(m) + rng.random(m)) / m
            for z in (16., rng.uniform(-16, 8, m)):
                pts.append(np.stack([a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, np.broadcast_to(z, m)], 1))
    return np.concatenate(pts) - V(149.5, 130, 0)
def dots(P, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    x, z = P[:, 0]*c + P[:, 2]*s, -P[:, 0]*s + P[:, 2]*c
    f = 620 / (620 - z); X, Y = x * f * .92, P[:, 1] * f * .92
    out = []
    for sel in (P[:, 2] >= 15, P[:, 2] < 15):
        q = np.stack([X[sel], Y[sel]], 1).round().astype(int); q = np.unique(q, axis=0)
        d = np.diff(q, axis=0, prepend=[[0, 0]])
        out.append("".join(f"m{a}{'' if b < 0 else ' '}{b}h0" for a, b in d))
    return out

# ---------- name, 5x7 pixels ----------
GL = dict(M="10001 11011 10101 10101 10001 10001 10001", A="01110 10001 10001 11111 10001 10001 10001",
          O="01110 10001 10001 10001 10001 10001 01110", R="11110 10001 10001 11110 10100 10010 10001",
          P="11110 10001 10001 11110 10000 10000 10000", H="10001 10001 10001 11111 10001 10001 10001",
          I="111 010 010 010 010 010 111")
def name(text, px):
    d, x = "", 0
    for ch in text:
        if ch == " ": x += 3; continue
        rows = GL[ch].split()
        for r, row in enumerate(rows):
            for c, b in enumerate(row):
                if b == "1": d += f"M{(x+c)*px:g} {r*px:g}h{px}v{px}h-{px}z"
        x += len(rows[0]) + 1
    return d, (x - 1) * px

def font(path, chars):
    f = TTFont(path); o = subset.Options(); o.flavor = "woff2"; o.layout_features = []
    s = subset.Subsetter(o); s.populate(text=chars); s.subset(f)
    b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
    return base64.b64encode(b.getvalue()).decode()

if __name__ == "__main__":
    f64 = font(sys.argv[1], RAMP)
    ang = [2 * math.pi * i / N for i in range(N)]
    pads = [march(rot(.5 * math.sin(a), -.3 + .16 * math.cos(a), .05 * math.sin(a + 1))) for a in ang]
    P = cloud(); mos = [dots(P, .62 * math.sin(a)) for a in ang]
    nm, w = name("MAOR OPHIR", 4)
    for theme, bg, ink, dim, acc in (("dark", "#0a0b09", "#ece7da", "#77756a", "#c6eb4e"), ("light", "#f6f5f0", "#17160f", "#a09d90", "#5b8500")):
        s = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 300" width="880" height="300"><style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{f64})}}text{{font:{FS}px J,monospace;fill:{ink};white-space:pre}}.a{{fill:{acc}}}path{{stroke:{ink};stroke-width:2.3;stroke-linecap:round;fill:none}}.b{{stroke:{dim};stroke-width:1.5}}.n{{stroke:none;fill:{ink}}}.s{{stroke:none;fill:{acc}}}.f{{visibility:hidden;animation:k {SECS}s step-end infinite}}@keyframes k{{0%{{visibility:visible}}{100/N:.4f}%{{visibility:hidden}}}}@media(prefers-reduced-motion:reduce){{.f{{animation:none}}.f0{{visibility:visible}}}}</style><rect width="880" height="300" fill="{bg}"/>'''
        s += f'<g transform="translate({150-w/2:g} 246)"><path class="s" transform="translate(2 2)" d="{nm}"/><path class="n" d="{nm}"/></g>'
        for i in range(N):
            a, b = ascii_frame(*pads[i], theme == "light")
            s += (f'<g class="f f{i}" style="animation-delay:{(i-N)*SECS/N:.3f}s"><g transform="translate(150 125)"><path class="b" d="{mos[i][1]}"/><path d="{mos[i][0]}"/></g>'
                  f'<g transform="translate(358 10)"><text>{a}</text><text class="a">{b}</text></g></g>')
        open(os.path.join(OUT, f"banner-{theme}.svg"), "w").write(s + "</svg>")
