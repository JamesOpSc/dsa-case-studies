"""
Reusable Windows 11-style rounded UI primitives for Tkinter.

Uses 4x supersampled corner sprites via Pillow (when available) tiled cleanly
with native Canvas fills/borders for anti-aliased, zero-lag rounded corners,
and gracefully falls back to pure-Tkinter smooth polygon curves if Pillow is absent.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False

from ui.theme import (
    APP_BG,
    CARD_BG,
    CARD_BORDER,
    FONTS,
    PUP_MAROON,
    TEXT_PRIMARY,
    car_colors_for_plate,
)


def _get_corner_sprites(
    widget: tk.Misc,
    radius: int,
    fill: str,
    outline: str,
    outline_width: int,
) -> Optional[Tuple[Any, Any, Any, Any]]:
    """Returns cached (nw, ne, sw, se) PhotoImage corner sprites scoped to the Tk root."""
    if not _HAS_PIL or radius < 2:
        return None

    try:
        toplevel = widget.winfo_toplevel()
    except tk.TclError:
        return None

    cache: Optional[Dict[tuple, Tuple[Any, Any, Any, Any]]] = getattr(
        toplevel, "_rounded_corner_cache", None
    )
    if cache is None:
        cache = {}
        setattr(toplevel, "_rounded_corner_cache", cache)

    key = (radius, fill, outline, outline_width)
    cached = cache.get(key)
    if cached is not None:
        return cached

    scale = 4
    margin = radius + 2
    box_px = 2 * margin
    hi_px = box_px * scale

    img = Image.new("RGBA", (hi_px, hi_px), (0, 0, 0, 0))
    drawer = ImageDraw.Draw(img)

    fill_arg: Optional[str] = fill if fill else None
    outline_arg: Optional[str] = outline if (outline and outline_width > 0) else None
    stroke_px = outline_width * scale if outline_arg else 0

    drawer.rounded_rectangle(
        [0, 0, hi_px - 1, hi_px - 1],
        radius=radius * scale,
        fill=fill_arg,
        outline=outline_arg,
        width=stroke_px,
    )

    down = img.resize((box_px, box_px), Image.Resampling.BOX)
    nw = ImageTk.PhotoImage(down.crop((0, 0, radius, radius)), master=toplevel)
    ne = ImageTk.PhotoImage(down.crop((box_px - radius, 0, box_px, radius)), master=toplevel)
    sw = ImageTk.PhotoImage(down.crop((0, box_px - radius, radius, box_px)), master=toplevel)
    se = ImageTk.PhotoImage(
        down.crop((box_px - radius, box_px - radius, box_px, box_px)), master=toplevel
    )

    sprites = (nw, ne, sw, se)
    cache[key] = sprites
    return sprites


def _rounded_polygon_points(x0: float, y0: float, x1: float, y1: float, r: float) -> List[float]:
    return [
        x0 + r, y0,
        x0 + r, y0,
        x1 - r, y0,
        x1 - r, y0,
        x1, y0,
        x1, y0 + r,
        x1, y0 + r,
        x1, y1 - r,
        x1, y1 - r,
        x1, y1,
        x1 - r, y1,
        x1 - r, y1,
        x0 + r, y1,
        x0 + r, y1,
        x0, y1,
        x0, y1 - r,
        x0, y1 - r,
        x0, y0 + r,
        x0, y0 + r,
        x0, y0,
    ]


def draw_rounded_rect(
    canvas: tk.Canvas,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    radius: int = 10,
    fill: str = "",
    outline: str = "",
    width: int = 1,
    dash: Optional[Tuple[int, ...]] = None,
    tags: Tuple[str, ...] = (),
) -> List[int]:
    """
    Draws a rounded rectangle on `canvas` within [x0, y0, x1, y1].

    Uses anti-aliased corner sprites for solid borders and falls back to
    a smooth polygon spline for dashed lines or environments without Pillow.
    """
    ix0, iy0, ix1, iy1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    w = ix1 - ix0
    h = iy1 - iy0
    if w <= 1 or h <= 1:
        return []

    r = max(2, min(int(radius), w // 2, h // 2))
    ow = max(0, int(width)) if outline else 0

    if dash is None and _HAS_PIL:
        sprites = _get_corner_sprites(canvas, r, fill, outline, ow)
        if sprites is not None:
            nw, ne, sw, se = sprites
            items: List[int] = []

            if fill:
                if ix1 - r > ix0 + r and iy1 - ow > iy0 + ow:
                    items.append(
                        canvas.create_rectangle(
                            ix0 + r, iy0 + ow, ix1 - r, iy1 - ow,
                            fill=fill, outline="", tags=tags,
                        )
                    )
                if iy1 - r > iy0 + r and r > ow:
                    items.append(
                        canvas.create_rectangle(
                            ix0 + ow, iy0 + r, ix0 + r, iy1 - r,
                            fill=fill, outline="", tags=tags,
                        )
                    )
                    items.append(
                        canvas.create_rectangle(
                            ix1 - r, iy0 + r, ix1 - ow, iy1 - r,
                            fill=fill, outline="", tags=tags,
                        )
                    )

            if outline and ow > 0:
                if ix1 - r > ix0 + r:
                    items.append(
                        canvas.create_rectangle(
                            ix0 + r, iy0, ix1 - r, iy0 + ow,
                            fill=outline, outline="", tags=tags,
                        )
                    )
                    items.append(
                        canvas.create_rectangle(
                            ix0 + r, iy1 - ow, ix1 - r, iy1,
                            fill=outline, outline="", tags=tags,
                        )
                    )
                if iy1 - r > iy0 + r:
                    items.append(
                        canvas.create_rectangle(
                            ix0, iy0 + r, ix0 + ow, iy1 - r,
                            fill=outline, outline="", tags=tags,
                        )
                    )
                    items.append(
                        canvas.create_rectangle(
                            ix1 - ow, iy0 + r, ix1, iy1 - r,
                            fill=outline, outline="", tags=tags,
                        )
                    )

            items.append(canvas.create_image(ix0, iy0, image=nw, anchor="nw", tags=tags))
            items.append(canvas.create_image(ix1 - r, iy0, image=ne, anchor="nw", tags=tags))
            items.append(canvas.create_image(ix0, iy1 - r, image=sw, anchor="nw", tags=tags))
            items.append(canvas.create_image(ix1 - r, iy1 - r, image=se, anchor="nw", tags=tags))
            return items

    # Pure-Tkinter smooth polygon fallback (also used for dashed rectangles)
    inset = ow / 2.0 if ow > 0 else 0.0
    px0, py0 = ix0 + inset, iy0 + inset
    px1, py1 = ix1 - 1 - inset, iy1 - 1 - inset
    if px1 <= px0 or py1 <= py0:
        return []
    pr = min(r, (px1 - px0) / 2.0, (py1 - py0) / 2.0)
    pts = _rounded_polygon_points(px0, py0, px1, py1, pr)
    poly_kwargs: Dict[str, Any] = {
        "smooth": True,
        "splinesteps": 24,
        "fill": fill,
        "outline": outline if ow > 0 else "",
        "width": ow,
        "tags": tags,
    }
    if dash is not None:
        poly_kwargs["dash"] = dash
    return [canvas.create_polygon(pts, **poly_kwargs)]


def draw_car_shape(
    canvas: tk.Canvas,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    plate: str,
    meta: str = "",
    facing: str = "right",
) -> List[int]:
    """
    Draws a top-down vector sedan inside [x0, y0, x1, y1] strictly using native
    Tkinter Canvas shapes (polygons, ovals, rectangles, lines, text) — zero
    PNG/JPEG images or sprite assets.
    """
    w = x1 - x0
    h = y1 - y0
    if w < 36 or h < 14:
        return []

    body_fill, cabin_accent, text_fg = car_colors_for_plate(plate)
    items: List[int] = []
    flip = facing == "left"

    def px(u: float) -> float:
        return (x1 - u * w) if flip else (x0 + u * w)

    def x_span(u0: float, u1: float) -> Tuple[float, float]:
        ax, bx = px(u0), px(u1)
        return (ax, bx) if ax <= bx else (bx, ax)

    inset_y = max(2.0, min(4.0, h * 0.14))
    by0 = y0 + inset_y
    by1 = y1 - inset_y
    bh = by1 - by0
    cy = (y0 + y1) / 2.0

    # 1. Four rubber tires peeking subtly from the wheel wells
    wheel_depth = max(2.0, min(4.0, inset_y + 1.0))
    for wu0, wu1 in ((0.14, 0.28), (0.70, 0.84)):
        wx0, wx1 = x_span(wu0, wu1)
        items.append(
            canvas.create_rectangle(
                wx0, y0, wx1, by0 + wheel_depth * 0.5,
                fill="#090D16", outline="#334155", width=1,
            )
        )
        items.append(
            canvas.create_rectangle(
                wx0, by1 - wheel_depth * 0.5, wx1, y1,
                fill="#090D16", outline="#334155", width=1,
            )
        )

    # 2. Side-view mirrors near front A-pillars
    if bh >= 12 and w >= 60:
        mx0, mx1 = x_span(0.71, 0.77)
        mir_h = max(2.0, inset_y * 0.85)
        items.append(
            canvas.create_oval(
                mx0, by0 - mir_h, mx1, by0 + 1,
                fill=body_fill, outline="#0F172A", width=1,
            )
        )
        items.append(
            canvas.create_oval(
                mx0, by1 - 1, mx1, by1 + mir_h,
                fill=body_fill, outline="#0F172A", width=1,
            )
        )

    # 3. Sculpted top-down sedan body polygon (tapered front nose, rounded rear)
    body_pts = [
        px(0.02), by0 + 0.14 * bh,
        px(0.02), by0 + 0.14 * bh,
        px(0.06), by0,
        px(0.74), by0,
        px(0.93), by0 + 0.08 * bh,
        px(0.99), by0 + 0.26 * bh,
        px(0.99), by0 + 0.26 * bh,
        px(0.99), by1 - 0.26 * bh,
        px(0.99), by1 - 0.26 * bh,
        px(0.93), by1 - 0.08 * bh,
        px(0.74), by1,
        px(0.06), by1,
        px(0.02), by1 - 0.14 * bh,
        px(0.02), by1 - 0.14 * bh,
    ]
    items.append(
        canvas.create_polygon(
            body_pts,
            smooth=True,
            splinesteps=16,
            fill=body_fill,
            outline="#0F172A",
            width=1,
        )
    )

    # 4. Headlights (front corners) & taillights (rear corners)
    if w >= 52 and bh >= 10:
        hx0, hx1 = x_span(0.91, 0.98)
        items.append(
            canvas.create_oval(
                hx0, by0 + 0.13 * bh, hx1, by0 + 0.35 * bh,
                fill="#FEF9C3", outline="#FDE047", width=1,
            )
        )
        items.append(
            canvas.create_oval(
                hx0, by1 - 0.35 * bh, hx1, by1 - 0.13 * bh,
                fill="#FEF9C3", outline="#FDE047", width=1,
            )
        )

        tx0, tx1 = x_span(0.02, 0.07)
        items.append(
            canvas.create_oval(
                tx0, by0 + 0.12 * bh, tx1, by0 + 0.33 * bh,
                fill="#EF4444", outline="#FCA5A5", width=1,
            )
        )
        items.append(
            canvas.create_oval(
                tx0, by1 - 0.33 * bh, tx1, by1 - 0.12 * bh,
                fill="#EF4444", outline="#FCA5A5", width=1,
            )
        )

    # 5. Front & rear windshields + subtle hood lines
    has_cabin = w >= 72 and bh >= 13
    if has_cabin:
        rear_win = [
            px(0.09), by0 + 0.22 * bh,
            px(0.16), by0 + 0.14 * bh,
            px(0.16), by1 - 0.14 * bh,
            px(0.09), by1 - 0.22 * bh,
        ]
        items.append(
            canvas.create_polygon(
                rear_win,
                fill="#0F172A",
                outline="#1E293B",
                width=1,
            )
        )

        front_win = [
            px(0.73), by0 + 0.13 * bh,
            px(0.84), by0 + 0.22 * bh,
            px(0.84), by1 - 0.22 * bh,
            px(0.73), by1 - 0.13 * bh,
        ]
        items.append(
            canvas.create_polygon(
                front_win,
                fill="#0F172A",
                outline=cabin_accent,
                width=1,
            )
        )
        items.append(
            canvas.create_line(
                px(0.76), by0 + 0.22 * bh, px(0.76), by1 - 0.22 * bh,
                fill=cabin_accent, width=1,
            )
        )

        # Subtle hood creases toward headlights
        items.append(
            canvas.create_line(
                px(0.85), by0 + 0.26 * bh, px(0.94), by0 + 0.30 * bh,
                fill=cabin_accent, width=1,
            )
        )
        items.append(
            canvas.create_line(
                px(0.85), by1 - 0.26 * bh, px(0.94), by1 - 0.30 * bh,
                fill=cabin_accent, width=1,
            )
        )

        roof_x0, roof_x1 = x_span(0.17, 0.72)
        items.append(
            canvas.create_rectangle(
                roof_x0, by0 + 0.13 * bh, roof_x1, by1 - 0.13 * bh,
                fill="", outline=cabin_accent, width=1,
            )
        )
    else:
        roof_x0, roof_x1 = x0 + 6, x1 - 6

    # 6. Legible plate & meta labels positioned safely inside the roof span
    roof_w = roof_x1 - roof_x0
    if meta and roof_w >= 86:
        meta_reserve = len(meta) * 6.5 + 10
        max_chars = max(4, int((roof_w - meta_reserve - 6) / 7.5))
        shown_plate = (
            plate if len(plate) <= max_chars else plate[: max_chars - 1] + "…"
        )
        items.append(
            canvas.create_text(
                roof_x0 + 4,
                cy,
                text=shown_plate,
                fill=text_fg,
                font=FONTS["canvas_plate"] if roof_w >= 110 else FONTS["canvas_meta"],
                anchor="w",
            )
        )
        items.append(
            canvas.create_text(
                roof_x1 - 4,
                cy,
                text=meta,
                fill=cabin_accent,
                font=FONTS["canvas_meta"],
                anchor="e",
            )
        )
    else:
        max_chars = max(4, int((roof_w - 6) / 6.8))
        shown_plate = (
            plate if len(plate) <= max_chars else plate[: max_chars - 1] + "…"
        )
        items.append(
            canvas.create_text(
                (roof_x0 + roof_x1) / 2.0,
                cy,
                text=shown_plate,
                fill=text_fg,
                font=FONTS["canvas_meta"],
                anchor="center",
            )
        )

    return items


def draw_street_road(
    canvas: tk.Canvas,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    mode: str = "stack",
) -> List[int]:
    """
    Draws an illustrated vertical asphalt street with sidewalks/curbs, white
    road shoulder lines, dashed yellow centerline, zebra crosswalks, and
    directional lane arrows using pure Canvas vector shapes.
    """
    w = x1 - x0
    h = y1 - y0
    if w < 30 or h < 40:
        return []

    items: List[int] = []
    curb_w = max(5.0, min(8.0, w * 0.06))
    rx0 = x0 + curb_w
    rx1 = x1 - curb_w
    rw = rx1 - rx0
    rcx = (rx0 + rx1) / 2.0

    # 1. Asphalt surface across the full roadbed
    items.append(
        canvas.create_rectangle(
            rx0, y0, rx1, y1,
            fill="#1A2230", outline="#334155", width=1,
        )
    )

    # 2. Left & right concrete sidewalk curbs with expansion joints
    for cx0, cx1 in ((x0, rx0), (rx1, x1)):
        items.append(
            canvas.create_rectangle(
                cx0, y0, cx1, y1,
                fill="#475569", outline="#64748B", width=1,
            )
        )
        jy = y0 + 28
        while jy < y1 - 8:
            items.append(
                canvas.create_line(
                    cx0 + 1, jy, cx1 - 1, jy,
                    fill="#334155", width=1,
                )
            )
            jy += 28

    # 3. Crisp solid white lane shoulder edges
    sh_in = max(4.0, curb_w * 0.65)
    for sx in (rx0 + sh_in, rx1 - sh_in):
        items.append(
            canvas.create_line(
                sx, y0 + 4, sx, y1 - 4,
                fill="#94A3B8", width=1,
            )
        )

    # 4. Top zebra crosswalk (and bottom crosswalk for Queue's two-gate loop)
    cw_h = 11.0
    stripe_w = max(5.0, min(8.0, rw * 0.08))
    stripe_gap = stripe_w * 1.1
    top_cw_y0 = y0 + 6
    top_cw_y1 = top_cw_y0 + cw_h
    crosswalk_bands = [(top_cw_y0, top_cw_y1)]
    bot_cw_y0 = y1 - 6 - cw_h
    if mode == "queue" and bot_cw_y0 > top_cw_y1 + 24:
        crosswalk_bands.append((bot_cw_y0, y1 - 6))
        center_y1 = bot_cw_y0 - 6
    else:
        center_y1 = y1 - 8

    cw_x0 = rx0 + sh_in + 4.0
    cw_x1 = rx1 - sh_in - 4.0
    cw_w = cw_x1 - cw_x0
    for by0, by1 in crosswalk_bands:
        if cw_w >= 2.0 * stripe_w + 4.0:
            n_stripes = max(2, int((cw_w + stripe_gap) // (stripe_w + stripe_gap)))
            even_gap = (cw_w - n_stripes * stripe_w) / (n_stripes - 1)
            for idx in range(n_stripes):
                sx = cw_x0 + idx * (stripe_w + even_gap)
                items.append(
                    canvas.create_rectangle(
                        sx, by0, sx + stripe_w, by1,
                        fill="#CBD5E1", outline="", tags=("street_crosswalk",),
                    )
                )
        elif cw_w >= stripe_w:
            sx = (cw_x0 + cw_x1 - stripe_w) / 2.0
            items.append(
                canvas.create_rectangle(
                    sx, by0, sx + stripe_w, by1,
                    fill="#CBD5E1", outline="", tags=("street_crosswalk",),
                )
            )

    # 5. Dashed yellow road centerline
    center_y0 = top_cw_y1 + 6
    if center_y1 > center_y0 + 12:
        items.append(
            canvas.create_line(
                rcx, center_y0, rcx, center_y1,
                fill="#F59E0B", dash=(10, 8), width=2,
            )
        )

    # 6. Painted asphalt directional arrows in upper & lower lane sections
    road_mid_y0 = center_y0 + 26
    road_mid_y1 = center_y1 - 26
    if road_mid_y1 > road_mid_y0 + 30 and rw >= 50:
        left_lane_x = (rx0 + sh_in + rcx) / 2.0
        right_lane_x = (rcx + rx1 - sh_in) / 2.0
        arrow_span = min(14.0, (road_mid_y1 - road_mid_y0) * 0.18)

        def _draw_arrow(ax: float, ay: float, direction: str) -> None:
            if direction == "up":
                y_tip, y_tail = ay - arrow_span / 2.0, ay + arrow_span / 2.0
            else:
                y_tip, y_tail = ay + arrow_span / 2.0, ay - arrow_span / 2.0
            items.append(
                canvas.create_line(
                    ax, y_tail, ax, y_tip,
                    fill="#475569", width=2, arrow=tk.LAST, arrowshape=(7, 8, 4),
                )
            )

        if mode == "queue":
            # Left exit return flow moving upward along the street back to REAR
            _draw_arrow(left_lane_x, y0 + h * 0.34, "up")
            _draw_arrow(right_lane_x, y0 + h * 0.34, "up")
            _draw_arrow(left_lane_x, y0 + h * 0.68, "up")
            _draw_arrow(right_lane_x, y0 + h * 0.68, "up")
        else:
            # Bidirectional dead-end holding street (pull out vs return to garage)
            _draw_arrow(left_lane_x, y0 + h * 0.34, "down")
            _draw_arrow(right_lane_x, y0 + h * 0.34, "up")
            _draw_arrow(left_lane_x, y0 + h * 0.68, "down")
            _draw_arrow(right_lane_x, y0 + h * 0.68, "up")

    return items


class RoundedCard(tk.Canvas):
    """
    Windows 11 Fluent rounded container card exposing an inner `self.body` Frame.

    Packs `self.body` natively inside the canvas padding so Tkinter geometry
    propagation (reqwidth/reqheight and responsive resizing) works automatically.
    """

    def __init__(
        self,
        parent: tk.Widget,
        outer_bg: str = APP_BG,
        fill: str = CARD_BG,
        border: str = CARD_BORDER,
        border_width: int = 1,
        radius: int = 12,
        padx: int = 12,
        pady: int = 10,
        auto_height: bool = False,  # kept for signature compatibility
    ) -> None:
        super().__init__(
            parent,
            width=1,
            height=1,
            bg=outer_bg,
            highlightthickness=0,
            bd=0,
        )
        self._outer_bg = outer_bg
        self._fill = fill
        self._border = border
        self._border_width = border_width
        self._radius = radius
        self._pad_x = padx
        self._pad_y = pady

        self.body = tk.Frame(self, bg=fill)
        self.body.pack(fill="both", expand=True, padx=padx, pady=pady)

        self.bind("<Configure>", lambda _e: self._redraw())

    def set_style(
        self,
        fill: Optional[str] = None,
        border: Optional[str] = None,
        outer_bg: Optional[str] = None,
    ) -> None:
        if outer_bg is not None:
            self._outer_bg = outer_bg
            super().configure(bg=outer_bg)
        if fill is not None:
            self._fill = fill
            self.body.configure(bg=fill)
        if border is not None:
            self._border = border
        self._redraw()

    def _redraw(self) -> None:
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2 or h <= 2:
            return

        self.delete("card_bg")
        draw_rounded_rect(
            self,
            0,
            0,
            w,
            h,
            radius=self._radius,
            fill=self._fill,
            outline=self._border,
            width=self._border_width,
            tags=("card_bg",),
        )
        self.tag_lower("card_bg")


class RoundedButton(tk.Canvas):
    """Windows 11 rounded action button supporting hover, press, and disabled states."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Optional[Callable[[], Any]] = None,
        outer_bg: str = CARD_BG,
        bg: str = PUP_MAROON,
        hover_bg: str = "#620000",
        fg: str = "#FFFFFF",
        border: str = "",
        disabled_bg: str = "#CBD5E1",
        disabled_fg: str = "#94A3B8",
        font: Tuple[object, ...] = FONTS["small_bold"],
        radius: int = 8,
        padx: int = 14,
        pady: int = 7,
        fill_width: bool = False,
    ) -> None:
        self._text = text
        self._command = command
        self._outer_bg = outer_bg
        self._bg = bg
        self._hover_bg = hover_bg
        self._fg = fg
        self._border = border
        self._disabled_bg = disabled_bg
        self._disabled_fg = disabled_fg
        self._font = font
        self._radius = radius
        self._padx = padx
        self._pady = pady
        self._fill_width = fill_width
        self._state = "normal"
        self._hovered = False
        self._pressed = False
        self._focused = False

        self._tk_font = tkfont.Font(root=parent, font=font)
        text_w = self._tk_font.measure(text)
        text_h = self._tk_font.metrics("linespace")
        init_w = text_w + 2 * padx + 4
        init_h = max(30, text_h + 2 * pady)

        super().__init__(
            parent,
            width=init_w,
            height=init_h,
            bg=outer_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", self._on_key_activate)
        self.bind("<space>", self._on_key_activate)
        self._redraw()

    def configure(self, cnf: Optional[Dict[str, Any]] = None, **kw: Any) -> Any:  # type: ignore[override]
        opts = dict(cnf or {}, **kw)
        changed = False
        if "state" in opts:
            self._state = str(opts.pop("state"))
            super().configure(
                cursor="" if self._state == "disabled" else "hand2",
                takefocus=0 if self._state == "disabled" else 1,
            )
            changed = True
        if "text" in opts:
            self._text = str(opts.pop("text"))
            if not self._fill_width:
                super().configure(width=self._tk_font.measure(self._text) + 2 * self._padx + 4)
            changed = True
        if "command" in opts:
            self._command = opts.pop("command")
        if "bg" in opts:
            self._bg = str(opts.pop("bg"))
            changed = True
        if "fg" in opts:
            self._fg = str(opts.pop("fg"))
            changed = True
        if opts:
            super().configure(**opts)
        if changed:
            self._redraw()
        return None

    config = configure

    def cget(self, key: str) -> Any:  # type: ignore[override]
        if key == "state":
            return self._state
        if key == "text":
            return self._text
        return super().cget(key)

    def __getitem__(self, key: str) -> Any:
        return self.cget(key)

    def _on_enter(self, _event: tk.Event) -> None:
        if self._state != "disabled":
            self._hovered = True
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event: tk.Event) -> None:
        if self._state != "disabled":
            self._pressed = True
            self._redraw()

    def _on_release(self, event: tk.Event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self._redraw()
        if (
            was_pressed
            and self._state != "disabled"
            and self._command is not None
            and 0 <= event.x <= self.winfo_width()
            and 0 <= event.y <= self.winfo_height()
        ):
            self._command()

    def _on_focus_in(self, _event: tk.Event) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event: tk.Event) -> None:
        self._focused = False
        self._redraw()

    def _on_key_activate(self, _event: tk.Event) -> Optional[str]:
        if self._state != "disabled" and self._command is not None:
            self._command()
            return "break"
        return None

    def _redraw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2:
            w = int(float(super().cget("width")))
        if h <= 2:
            h = int(float(super().cget("height")))

        if self._state == "disabled":
            fill = self._disabled_bg
            fg = self._disabled_fg
            outline = ""
            outline_w = 0
        elif self._pressed or self._hovered:
            fill = self._hover_bg
            fg = self._fg
            outline = "#F5B82E" if self._focused else self._border
            outline_w = 2 if self._focused else (1 if outline else 0)
        else:
            fill = self._bg
            fg = self._fg
            outline = "#F5B82E" if self._focused else self._border
            outline_w = 2 if self._focused else (1 if outline else 0)

        draw_rounded_rect(
            self,
            0,
            0,
            w,
            h,
            radius=self._radius,
            fill=fill,
            outline=outline,
            width=outline_w,
        )
        self.create_text(
            w / 2,
            h / 2,
            text=self._text,
            fill=fg,
            font=self._font,
            anchor="center",
        )


class RoundedBadge(tk.Canvas):
    """Pill-shaped status badge exposing `.configure(text=..., bg=..., fg=...)` & `.cget('text')`."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str = "",
        outer_bg: str = APP_BG,
        bg: str = "#E2E8F0",
        fg: str = TEXT_PRIMARY,
        font: Tuple[object, ...] = FONTS["badge"],
        padx: int = 12,
        pady: int = 5,
        radius: Optional[int] = None,
    ) -> None:
        self._text = text
        self._outer_bg = outer_bg
        self._pill_bg = bg
        self._fg = fg
        self._font = font
        self._padx = padx
        self._pady = pady
        self._custom_radius = radius
        self._tk_font = tkfont.Font(root=parent, font=font)

        w, h = self._measure()
        super().__init__(
            parent,
            width=w,
            height=h,
            bg=outer_bg,
            highlightthickness=0,
            bd=0,
        )
        self.bind("<Configure>", lambda _e: self._redraw())
        self._redraw()

    def _measure(self) -> Tuple[int, int]:
        w = max(24, self._tk_font.measure(self._text) + 2 * self._padx)
        h = max(18, self._tk_font.metrics("linespace") + 2 * self._pady)
        return w, h

    def configure(self, cnf: Optional[Dict[str, Any]] = None, **kw: Any) -> Any:  # type: ignore[override]
        opts = dict(cnf or {}, **kw)
        changed = False
        if "text" in opts:
            self._text = str(opts.pop("text"))
            changed = True
        if "bg" in opts:
            self._pill_bg = str(opts.pop("bg"))
            changed = True
        if "fg" in opts:
            self._fg = str(opts.pop("fg"))
            changed = True
        if "outer_bg" in opts:
            self._outer_bg = str(opts.pop("outer_bg"))
            super().configure(bg=self._outer_bg)
            changed = True
        if opts:
            super().configure(**opts)
        if changed:
            w, h = self._measure()
            super().configure(width=w, height=h)
            self._redraw()
        return None

    config = configure

    def cget(self, key: str) -> Any:  # type: ignore[override]
        if key == "text":
            return self._text
        if key == "bg":
            return self._pill_bg
        if key == "fg":
            return self._fg
        return super().cget(key)

    def _redraw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2:
            w = int(float(super().cget("width")))
        if h <= 2:
            h = int(float(super().cget("height")))
        radius = self._custom_radius if self._custom_radius is not None else max(6, h // 2)
        draw_rounded_rect(
            self,
            0,
            0,
            w,
            h,
            radius=radius,
            fill=self._pill_bg,
            outline="",
            width=0,
        )
        self.create_text(
            w / 2,
            h / 2,
            text=self._text,
            fill=self._fg,
            font=self._font,
            anchor="center",
        )


class RoundedEntry(tk.Canvas):
    """Windows 11 Fluent rounded text input housing a clean inner `tk.Entry`."""

    def __init__(
        self,
        parent: tk.Widget,
        textvariable: tk.StringVar,
        outer_bg: str = CARD_BG,
        fill: str = "#FFFFFF",
        border: str = CARD_BORDER,
        focus_border: str = PUP_MAROON,
        font: Tuple[object, ...] = FONTS["plate_entry"],
        radius: int = 8,
        width: int = 14,
    ) -> None:
        self._fill = fill
        self._border = border
        self._focus_border = focus_border
        self._radius = radius
        self._focused = False

        tk_font = tkfont.Font(root=parent, font=font)
        h = max(34, tk_font.metrics("linespace") + 14)

        super().__init__(
            parent,
            width=110,
            height=h,
            bg=outer_bg,
            highlightthickness=0,
            bd=0,
        )

        self.entry = tk.Entry(
            self,
            textvariable=textvariable,
            width=width,
            bg=fill,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            font=font,
        )
        self._win_id = self.create_window(10, h // 2, window=self.entry, anchor="w")

        self.bind("<Configure>", self._on_configure)
        self.entry.bind("<FocusIn>", self._on_focus_in, add="+")
        self.entry.bind("<FocusOut>", self._on_focus_out, add="+")
        self.bind("<Button-1>", lambda _e: self.entry.focus_set())

    def _on_focus_in(self, _event: tk.Event) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event: tk.Event) -> None:
        self._focused = False
        self._redraw()

    def _on_configure(self, event: tk.Event) -> None:
        w = max(20, event.width)
        h = max(24, event.height)
        self.coords(self._win_id, 10, h // 2)
        self.itemconfigure(self._win_id, width=max(10, w - 20))
        self._redraw()

    def _redraw(self) -> None:
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2 or h <= 2:
            return
        self.delete("entry_bg")
        draw_rounded_rect(
            self,
            0,
            0,
            w,
            h,
            radius=self._radius,
            fill=self._fill,
            outline=self._focus_border if self._focused else self._border,
            width=2 if self._focused else 1,
            tags=("entry_bg",),
        )
        self.tag_lower("entry_bg")
