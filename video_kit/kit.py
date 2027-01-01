"""Shared visual language for paper videos: type, colour, narration sync, photos, vectors.

Colour rule: one colour per concept for the whole film.
  LANG  = the language model      VIS = the vision / segmentation side
  KEY   = the paper's one new idea (token, its vector, and the mask it becomes)
"""
import json
import os
from contextlib import contextmanager
from pathlib import Path

import manimpango
import numpy as np
from manim import *
from PIL import Image
from scipy import ndimage as ndi

KIT = Path(__file__).parent
VDIR = Path(os.environ["DISTILL_VIDEO_DIR"])
ASSETS = VDIR / "assets"
AUDIO = VDIR / "build/audio"
MANIFEST = json.loads((AUDIO / "manifest.json").read_text())
for _f in (KIT / "fonts").glob("*.otf"):
    manimpango.register_font(str(_f))

# ---------- named styles ----------
# A video picks a style with a one-word file `style` in its folder (or env DISTILL_STYLE).
# Without one it gets "classic", the original 3b1b-like dark look, unchanged.
# Besides the semantic colours (KEY, LANG, VIS, BAD), every style defines the same spare
# accents (WARM, GOLD, TEAL, PINE, ROSE) and SOFT (secondary ink), so a scene written
# with these names renders in any style. SERIF is the text face whatever its shape.
STYLES = {
    "classic": dict(
        SERIF="CMU Serif", MONO="CMU Typewriter Text",
        BG="#0C0E12", INK="#F2EFE6", MUTE="#8C93A1", FAINT="#2B303B", SOFT="#BFC3CC",
        LANG="#58C4DD", VIS="#83C167", KEY="#FFD84D", BAD="#FC6255",
        WARM="#F5A04A", GOLD="#E8C11C", TEAL="#4FD1C5", PINE="#5CA160", ROSE="#D147BD",
        STROKE=1.0, RADIUS=1.0, ROUND=False, MASK_BG=(22, 25, 32)),
    # The blog's look (pages.narang99.in): warm ink on warm paper, bougainvillea accents,
    # IBM Plex, slightly thicker strokes with round caps and joints, rounder corners.
    "pages": dict(
        SERIF="IBM Plex Sans", MONO="IBM Plex Mono",
        BG="#F6F4F0", INK="#161514", MUTE="#8D8983", FAINT="#E6E2DC", SOFT="#45423F",
        LANG="#3F6F78", VIS="#6E8262", KEY="#B5487A", BAD="#A8432F",
        WARM="#D9804A", GOLD="#CF9520", TEAL="#3F6F78", PINE="#4F6247", ROSE="#D77EA6",
        STROKE=1.25, RADIUS=1.6, ROUND=True, MASK_BG=None),
}
STYLE = os.environ.get("DISTILL_STYLE") or (
    (VDIR / "style").read_text().strip() if (VDIR / "style").exists() else "classic")
_S = STYLES[STYLE]
SERIF, MONO = _S["SERIF"], _S["MONO"]
BG, INK, MUTE, FAINT, SOFT = _S["BG"], _S["INK"], _S["MUTE"], _S["FAINT"], _S["SOFT"]
LANG, VIS, KEY, BAD = _S["LANG"], _S["VIS"], _S["KEY"], _S["BAD"]
WARM, GOLD, TEAL, PINE, ROSE = _S["WARM"], _S["GOLD"], _S["TEAL"], _S["PINE"], _S["ROSE"]
RADIUS = _S["RADIUS"]
config.background_color = BG

if _S["STROKE"] != 1.0 or _S["ROUND"]:
    # Style-wide stroke weight and round line ends, applied where every VMobject is made,
    # so scenes don't have to repeat it. Text has stroke 0, so it is untouched.
    _vm_init = VMobject.__init__

    def _styled_init(self, *a, stroke_width=4, cap_style=CapStyleType.AUTO, joint_type=None, **k):
        if _S["ROUND"]:
            cap_style = CapStyleType.ROUND if cap_style == CapStyleType.AUTO else cap_style
            joint_type = joint_type or LineJointType.ROUND
        if stroke_width is not None:
            stroke_width *= _S["STROKE"]
        _vm_init(self, *a, stroke_width=stroke_width, cap_style=cap_style,
                 joint_type=joint_type, **k)

    VMobject.__init__ = _styled_init

if RADIUS != 1.0:
    class SurroundingRectangle(SurroundingRectangle):  # noqa: F811  rounder highlight boxes
        def __init__(self, *m, corner_radius=None, **k):
            super().__init__(*m, corner_radius=0.06 * RADIUS if corner_radius is None else corner_radius, **k)


def T(s, size=32, color=INK, font=SERIF, **kw):
    """Text rendered large then scaled: avoids Pango's bad kerning at small sizes."""
    big = min(144, 144 * 24 / max(len(s), 1))  # Pango wraps lines that get too wide
    return Text(s, font=font, font_size=big, color=color, **kw).scale(size / big)


def para(lines, size=32, color=INK, buff=0.16, align=LEFT, **kw):
    return VGroup(*[T(l, size, color, **kw) for l in lines]).arrange(DOWN, buff=buff, aligned_edge=align)


def tex(s, size=0.5, color=INK):
    """Math via matplotlib's Computer Modern, so no LaTeX install is needed.
    One submobject per glyph, in reading order. `size` ~ height of a capital, in units."""
    from matplotlib import rcParams
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import text_to_path
    rcParams["mathtext.fontset"] = "cm"
    info, gmap, rects = text_to_path.get_glyphs_mathtext(FontProperties(size=12), f"${s}$")
    out = []
    k = size / (0.7 * text_to_path.FONT_SCALE)

    def shape(verts, codes, x, y, sc):
        v = np.asarray(verts, float) * sc + [x, y]
        d, i = [], 0
        names = {1: "M", 2: "L", 3: "Q", 4: "C"}
        step = {1: 1, 2: 1, 3: 2, 4: 3}
        while i < len(codes):
            c = int(codes[i])
            if c == 79:
                d.append("Z"); i += 1; continue
            if c not in names:
                i += 1; continue
            n = step[c]
            d.append(names[c] + " ".join(f"{a * k:.5f},{-b * k:.5f}" for a, b in v[i:i + n]))
            i += n
        return " ".join(d)

    for gid, x, y, sc in info:
        verts, codes = gmap[gid]
        if len(verts):
            out.append(shape(verts, codes, x, y, sc))
    for verts, codes in rects:
        out.append(shape(verts, codes, 0, 0, 1))
    import svgelements as se
    g = VGroup(*[VMobjectFromSVGPath(se.Path(d)).flip(RIGHT, about_point=ORIGIN) for d in out])
    return g.set_fill(color, 1).set_stroke(width=0).center()


class Beat:
    def __init__(self, scene, bid):
        self.s, self.id = scene, bid
        self.t0, self.b = scene.time, MANIFEST[bid]

    def at(self, i, dt=0.0):
        """Wait until sentence i starts (plus dt seconds)."""
        self._until(self.t0 + self.b["cues"][i] + dt, f"cue {i}+{dt}")

    def until_left(self, sec):
        self._until(self.t0 + self.b["dur"] - sec, f"left {sec}")

    def _until(self, t, what):
        gap = t - self.s.time
        if gap > 0.02:
            self.s.wait(gap)
        elif gap < -0.25:
            print(f"LATE {type(self.s).__name__}/{self.id} {what}: {-gap:.2f}s behind", flush=True)


class PaperScene(Scene):
    @property
    def time(self):
        return self.renderer.time

    def play(self, *a, **k):
        """Play, then report any text left partly outside the frame."""
        super().play(*a, **k)
        seen = self.__dict__.setdefault("_off", set())
        for top in self.mobjects:
            for m in top.get_family():
                if isinstance(m, Text) and len(m) and m.text not in seen:
                    (x0, y0, _), (x1, y1, _) = m.get_corner(DL), m.get_corner(UR)
                    if x0 < -7.06 or x1 > 7.06 or y0 < -3.95 or y1 > 3.95:
                        seen.add(m.text)
                        print(f"OFFSCREEN {type(self).__name__} at {self.time:.1f}s: {m.text!r}", flush=True)

    @contextmanager
    def beat(self, bid):
        b = Beat(self, bid)
        self.add_sound(str(AUDIO / f"{bid}.wav"))
        yield b
        b._until(b.t0 + b.b["dur"], "end")

    def clear_all(self, rt=0.6):
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=rt)


# ---------- photos and masks ----------
def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def photo(name, height=4.0):
    return ImageMobject(np.asarray(Image.open(ASSETS / f"{name}.png").convert("RGBA"))).set(height=height)


def mask_array(name, which="lisa"):
    return np.asarray(Image.open(ASSETS / f"{name}.mask_{which}.png").convert("L"), float) / 255


def mask_over(ph, name, which="lisa", color=KEY, dim=0.62, fill=0.42):
    """Overlay for photo `ph`: dims everything outside the mask, tints and outlines it."""
    m = mask_array(name, which)
    edge = np.clip(ndi.maximum_filter(m, 7) - ndi.minimum_filter(m, 5), 0, 1)
    a = np.zeros((*m.shape, 4))
    a[..., :3] = _rgb(color) * np.clip(m + edge, 0, 1)[..., None]
    a[..., 3] = 255 * np.clip((1 - m) * dim + m * fill + edge, 0, 1)
    return ImageMobject(a.astype("uint8")).match_height(ph).move_to(ph)


def mask_only(name, height, which="lisa", color=KEY):
    m = mask_array(name, which)
    a = np.zeros((*m.shape, 4))
    a[..., :3] = np.array(_S["MASK_BG"] or _rgb(BG)) * (1 - m[..., None]) + _rgb(color) * m[..., None]
    a[..., 3] = 255
    return ImageMobject(a.astype("uint8")).set(height=height)


def frame_of(mob, color=FAINT, w=2):
    if RADIUS != 1.0:
        return RoundedRectangle(corner_radius=0.06 * RADIUS, width=mob.width, height=mob.height,
                                stroke_color=color, stroke_width=w).move_to(mob)
    return Rectangle(width=mob.width, height=mob.height, stroke_color=color, stroke_width=w).move_to(mob)


# ---------- diagram parts ----------
def vec(n=10, color=LANG, seed=0, cell=0.2, horizontal=False):
    """An embedding: a strip of cells whose brightness stands for the numbers."""
    r = np.random.default_rng(seed).uniform(0.12, 1, n)
    g = VGroup(*[Square(cell, stroke_width=0.8, stroke_color=BG, fill_opacity=1,
                        fill_color=interpolate_color(ManimColor(BG), ManimColor(color), float(v))) for v in r])
    return g.arrange(RIGHT if horizontal else DOWN, buff=0)


def chip(s, color=INK, size=26, font=SERIF, pad=0.16, fill=0.10, h=None):
    t = T(s, size, color, font=font)
    b = RoundedRectangle(corner_radius=0.09 * RADIUS, width=t.width + 2 * pad, height=h or 0.5,
                         stroke_color=color, stroke_width=1.6, fill_color=color, fill_opacity=fill)
    t.move_to(b)
    if set(s) & set("gjpqy"):  # sit on the baseline, not the descender
        t.shift(DOWN * size * 0.0014)
    return VGroup(b, t)


def module(title, sub=None, color=LANG, w=3.0, h=1.6, size=30):
    b = RoundedRectangle(corner_radius=min(0.16 * RADIUS, h / 2), width=w, height=h, stroke_color=color, stroke_width=2.5,
                         fill_color=color, fill_opacity=0.09)
    t = VGroup(T(title, size, INK))
    if sub:
        t.add(T(sub, size * 0.72, color))
    return VGroup(b, t.arrange(DOWN, buff=0.13).move_to(b))


def cite(what, paper, arxiv):
    """Pointer to an outside paper, for the bottom of the frame."""
    return T(f"{what}: {paper}, arXiv {arxiv}", 24, MUTE).move_to([0, -3.65, 0])


def link(a, b, color=MUTE, w=3, buff=0.12, tip=0.18):
    return Arrow(a, b, buff=buff, color=color, stroke_width=w, tip_length=tip,
                 max_tip_length_to_length_ratio=0.5, max_stroke_width_to_length_ratio=20)
