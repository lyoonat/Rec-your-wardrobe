"""Build docs/readme/banner.svg for the README: Public Sans + SUITE text baked in as outlines.
Needs fonttools (pip install fonttools) and both fonts installed in ~/Library/Fonts."""
import math, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONTS = "/Users/nsl/Library/Fonts/"
OUT = __import__("os").path.join(__import__("os").path.dirname(__file__), "banner.svg")


class Face:
    def __init__(self, path):
        self.f = TTFont(path)
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm
        self.kern = {}
        # GPOS pair kerning is skipped: these short lines read fine without it.

    def glyph(self, ch):
        return self.cmap.get(ord(ch), self.cmap.get(ord("?")))

    def advance(self, ch, size, tracking=0):
        return self.gs[self.glyph(ch)].width * size / self.upm + tracking

    def path(self, ch, size, x, y, angle=0.0):
        """SVG path data for one glyph, origin (baseline-left) at x,y, rotated by angle (radians)."""
        s = size / self.upm
        c, si = math.cos(angle), math.sin(angle)
        # font units are y-up; flip, scale, rotate, translate
        t = (s * c, s * si, s * si, -s * c, x, y)
        pen = SVGPathPen(self.gs)
        self.gs[self.glyph(ch)].draw(TransformPen(pen, t))
        return pen.getCommands()


def straight(face, text, size, x, y, tracking=0, anchor="start"):
    w = sum(face.advance(ch, size, tracking) for ch in text) - tracking
    if anchor == "end":
        x -= w
    elif anchor == "middle":
        x -= w / 2
    out = []
    for ch in text:
        if ch != " ":
            out.append(face.path(ch, size, x, y))
        x += face.advance(ch, size, tracking)
    return " ".join(out)


def on_quad(face, text, size, p0, p1, p2, tracking=0):
    """Lay text centred along a quadratic Bezier, like <textPath startOffset=50% text-anchor=middle>."""
    N = 2000
    pts = []
    for i in range(N + 1):
        t = i / N
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    lens = [0.0]
    for a, b in zip(pts, pts[1:]):
        lens.append(lens[-1] + math.dist(a, b))
    total = lens[-1]

    def at(d):
        d = max(0, min(total, d))
        lo, hi = 0, N
        while lo < hi:
            mid = (lo + hi) // 2
            if lens[mid] < d:
                lo = mid + 1
            else:
                hi = mid
        i = max(1, lo)
        (x0, y0), (x1, y1) = pts[i - 1], pts[i]
        return x1, y1, math.atan2(y1 - y0, x1 - x0)

    w = sum(face.advance(ch, size, tracking) for ch in text) - tracking
    d = total / 2 - w / 2
    out = []
    for ch in text:
        adv = face.advance(ch, size, tracking)
        gw = adv - tracking
        if ch != " ":
            # place glyph by its midpoint on the curve, rotated to the tangent (as SVG textPath does)
            mx, my, ang = at(d + gw / 2)
            x = mx - math.cos(ang) * gw / 2
            y = my - math.sin(ang) * gw / 2
            out.append(face.path(ch, size, x, y, ang))
        d += adv
    return " ".join(out)



W, H = 1280, 400
medium = Face(FONTS + "PublicSans-Medium.otf")
regular = Face(FONTS + "PublicSans-Regular.otf")
suite = Face(FONTS + "SUITE-Medium.ttf")

line1 = on_quad(medium, "It's 15° today", 50, (330, 270), (640, 236), (950, 272), tracking=-0.6)
line2 = on_quad(medium, "So what do I wear?", 50, (350, 330), (660, 296), (970, 334), tracking=-0.6)
lab_l = straight(suite, "OTBOO · 옷장을 부탁해", 14, 40, 42, tracking=1.2)
lab_r = straight(regular, "CODEIT SPRINT · 2026", 12.5, W - 40, 42, tracking=1.6, anchor="end")
lab_b = straight(regular, "OTBOO.XYZ", 12.5, W - 40, H - 22, tracking=1.6, anchor="end")
lab_bl = straight(regular, "REC YOUR WARDROBE", 12.5, 40, H - 22, tracking=1.6)

# a coat hanger drawn as one glowing line, like the eye on the Blink thumbnail
hanger = ("M 640 128 L 640 117 C 640 107 653 104 653 92 C 653 82 646 76 638 76 "
          "C 630 76 624 82 624 89 "
          "M 640 128 L 540 176 Q 528 183 542 185 L 738 185 Q 752 183 740 176 Z")

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <!-- README banner for Rec-your-wardrobe. Text is converted to outlines so GitHub shows the real fonts. -->
  <title>It's 15° today. So what do I wear?</title>
  <defs>
    <radialGradient id="bg" cx="62%" cy="12%" r="90%">
      <stop offset="0" stop-color="#4a6a48"/><stop offset=".5" stop-color="#2d4634"/><stop offset="1" stop-color="#17241b"/>
    </radialGradient>
    <radialGradient id="teal" cx="6%" cy="100%" r="50%">
      <stop offset="0" stop-color="#1e6e6e" stop-opacity=".5"/><stop offset="1" stop-color="#1e6e6e" stop-opacity="0"/>
    </radialGradient>
    <filter id="bloom" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
      <feGaussianBlur in="SourceGraphic" stdDeviation=".7" result="core"/>
      <feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b1"/>
      <feGaussianBlur in="SourceGraphic" stdDeviation="9" result="b2"/>
      <feGaussianBlur in="SourceGraphic" stdDeviation="24" result="b3"/>
      <feComponentTransfer in="b3" result="b3d"><feFuncA type="linear" slope=".55"/></feComponentTransfer>
      <feMerge><feMergeNode in="b3d"/><feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="core"/></feMerge>
    </filter>
  </defs>
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" fill="url(#teal)"/>
  <g filter="url(#bloom)">
    <path d="{hanger}" fill="none" stroke="#fff3dc" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
    <g fill="#fff3dc"><path d="{line1}"/><path d="{line2}"/></g>
  </g>
  <g fill="#eef1e8" fill-opacity=".58">
    <path d="{lab_l}"/><path d="{lab_r}"/><path d="{lab_b}"/><path d="{lab_bl}"/>
  </g>
  <line x1="40" y1="64" x2="{W-40}" y2="64" stroke="#eef1e8" stroke-opacity=".16"/>
  <line x1="40" y1="{H-50}" x2="{W-40}" y2="{H-50}" stroke="#eef1e8" stroke-opacity=".16"/>
</svg>
'''
open(OUT, "w").write(svg)
print("wrote", OUT, len(svg), "bytes")
