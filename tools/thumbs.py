"""Draws the IRIS and Wolt-clone project pictures.
Usage: python tools/thumbs.py JetBrainsMono-Bold.woff2 Heebo-hebrew-800.woff2"""
import math, os, sys
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from banner import font, OUT

BG, INK, DIM, ACC = "#0a0b09", "#ece7da", "#77756a", "#c6eb4e"
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" width="640" height="400"><style>'
save = lambda n, s: open(os.path.join(OUT, "projects", n), "w").write(s)

def glyph(f, ch, cx, cy, size, extra=""):
    gs, g = f.getGlyphSet(), f.getBestCmap()[ord(ch)]
    pen = SVGPathPen(gs); gs[g].draw(pen); k = size / f["head"].unitsPerEm
    return f'<path {extra} transform="translate({cx - gs[g].width*k/2:.1f} {cy}) scale({k:.4f} {-k:.4f})" d="{pen.getCommands()}"/>'

def iris(heebo):
    f = TTFont(heebo); X = (70, 160, 250); T = 7.5
    # the gaze visits each letter in turn; the ring round a letter fills while it dwells
    s = HEAD + f'''.e{{animation:e {T}s ease-in-out infinite}}@keyframes e{{0%,28%{{transform:translate(15px,9px)}}33%,61%{{transform:translate(0,12px)}}66%,94%{{transform:translate(-15px,9px)}}100%{{transform:translate(15px,9px)}}}}
.r{{fill:none;stroke:{ACC};stroke-width:4;stroke-dasharray:1;stroke-dashoffset:1;animation:r {T}s linear infinite}}@keyframes r{{0%{{stroke-dashoffset:1}}24%,30%{{stroke-dashoffset:0;opacity:1}}33%{{stroke-dashoffset:0;opacity:0}}34%,100%{{stroke-dashoffset:1;opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.e,.r{{animation:none}}}}</style><rect width="320" height="200" fill="{BG}"/>
<clipPath id="c"><path d="M88 62Q160-8 232 62Q160 122 88 62Z"/></clipPath><g clip-path="url(#c)"><path d="M88 62Q160-8 232 62Q160 122 88 62Z" fill="{INK}"/><g class="e"><circle cx="160" cy="56" r="29" fill="{BG}"/>'''
    for i in range(40):
        a = 2 * math.pi * i / 40; r = 26 if i % 2 else 23
        s += f'<path stroke="{ACC}" stroke-width="1.8" d="M{160+14*math.cos(a):.1f} {56+14*math.sin(a):.1f}L{160+r*math.cos(a):.1f} {56+r*math.sin(a):.1f}"/>'
    s += f'<circle cx="167" cy="49" r="4" fill="{INK}"/></g></g>'
    for i, (x, ch) in enumerate(zip(X[::-1], "אבג")):
        box = f'd="M{x} 118h22a8 8 0 0 1 8 8v44a8 8 0 0 1-8 8h-44a8 8 0 0 1-8-8v-44a8 8 0 0 1 8-8z" pathLength="1"'
        s += f'<path {box} fill="none" stroke="{DIM}" stroke-width="1.5"/><path class="r" style="animation-delay:{(i-3)*T/3:.2f}s" {box}/>' + glyph(f, ch, x, 163, 42, f'fill="{INK}"')
    save("iris.svg", s + "</svg>")

def wolt(mono):
    f64 = font(mono, "acept()queworks "); T, Y = 4, (52, 84, 116, 148)
    s = HEAD + f'''@font-face{{font-family:J;src:url(data:font/woff2;base64,{f64})}}text{{font:15px J,monospace;fill:{INK};text-anchor:middle}}.d{{fill:{ACC}}}@media(prefers-reduced-motion:reduce){{.d{{display:none}}}}</style><rect width="320" height="200" fill="{BG}"/>
<g fill="none" stroke="{DIM}" stroke-width="1.5">'''
    paths = []
    for i, y in enumerate(Y):
        a = (66, 100, 134)[i % 3]
        paths.append(f"M18 {a}C60 {a} 70 100 104 100H166C200 100 200 {y} 226 {y}H262")
    for a in (66, 100, 134): s += f'<path d="M18 {a}C60 {a} 70 100 104 100"/>'
    for y in Y: s += f'<path d="M166 100C200 100 200 {y} 226 {y}"/>'
    s += '</g>'
    for a in (66, 100, 134): s += f'<rect x="10" y="{a-8}" width="16" height="16" rx="3" fill="{BG}" stroke="{INK}" stroke-width="2"/>'
    s += f'<rect x="100" y="84" width="70" height="32" rx="4" fill="{BG}" stroke="{INK}" stroke-width="2"/>'
    for x in (114, 128, 142, 156): s += f'<path d="M{x} 92v16" stroke="{DIM}" stroke-width="3"/>'
    for y in Y: s += f'<rect x="226" y="{y-11}" width="74" height="22" rx="4" fill="{BG}" stroke="{INK}" stroke-width="2"/>'
    for i, p in enumerate(paths):
        for k in (0, 1):
            s += f'<circle class="d" r="5"><animateMotion dur="{T}s" begin="{-(i*T/4 + k*T/2 + k*.3):.2f}s" repeatCount="indefinite" path="{p}"/></circle>'
    save("wolt.svg", s + '<text x="50" y="180">accept()</text><text x="135" y="180">queue</text><text x="263" y="180">workers</text></svg>')

if __name__ == "__main__":
    iris(sys.argv[2]); wolt(sys.argv[1])
