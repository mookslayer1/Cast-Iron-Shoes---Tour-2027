#!/usr/bin/env python3
"""Draw a phone-sized tour map (PNG) from a stops file.

    python3 make_map.py stops.json out.png

stops.json (kept private, not in this repo):
{
  "band": "Cast Iron Shoes",
  "title": "UK & Ireland 2027",
  "updated": "2026-12-09",
  "stops": [   # one entry per booked or pencilled date, in any order
    {"date": "2027-07-24", "end": "2027-07-25", "venue": "Hexham Bluegrass Festival",
     "town": "Hexham", "lat": 54.971, "lng": -2.101, "status": "pencilled"}
  ],
  "ferries": [ # optional, drawn as dashed sea crossings
    {"from": [53.40, -3.02], "to": [54.62, -5.90], "label": "Ferry out · 15 Aug", "label_pos": "below"}
  ],
  "places": [ # optional faint reference towns ("side": "left" puts the name left of the dot)
    {"name": "Dublin", "lat": 53.35, "lng": -6.26, "side": "left"}
  ],
  "footer": ["Still to book: 11–12, 14 Aug", "Free: 26–29 Jul"]
}
status is "confirmed" or "pencilled". Stops in the same town share one pin.
Needs only matplotlib. Outlines: Natural Earth (public domain). Fonts: OFL.
"""
import json, math, sys, datetime as dt
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon, FancyBboxPatch, Circle
import matplotlib.patheffects as pe

HERE = Path(__file__).resolve().parent
for f in (HERE / "fonts").glob("*.ttf"):
    fm.fontManager.addfont(str(f))
RYE, REG, SEMI, BOLD = "Rye", "Archivo Regular", "Archivo SemiBold", "Archivo ExtraBold"

PAPER, INK, MUTED, LINE = "#fbfaf7", "#16181b", "#62666c", "#d9d5cc"
SEA, LAND, BORDER, ACC = "#dcecec", "#f4f1ea", "#bdb7aa", "#0f7f81"
STATUS = {"confirmed": ("#1f8a4c", "Confirmed"), "pencilled": ("#c98a00", "Pencilled in")}


def fdate(s):
    return dt.date.fromisoformat(s)


def day_label(a, b=None):
    A = fdate(a)
    if not b or b == a:
        return A.strftime("%a %-d %b")
    B = fdate(b)
    if A.month == B.month:
        return f"{A.strftime('%a %-d')} – {B.strftime('%a %-d %b')}"
    return f"{A.strftime('%a %-d %b')} – {B.strftime('%a %-d %b')}"


def main(src, out):
    data = json.loads(Path(src).read_text())
    coast = json.loads((HERE / "coast.json").read_text())
    stops = sorted(data["stops"], key=lambda s: s["date"])

    # group stops by town (one pin per town, numbered in date order)
    groups = []
    for s in stops:
        key = (s.get("town") or s["venue"]).strip().lower()
        g = next((g for g in groups if g["key"] == key), None)
        if not g:
            g = {"key": key, "town": s.get("town") or s["venue"], "lat": s["lat"], "lng": s["lng"], "stops": []}
            groups.append(g)
        g["stops"].append(s)
    for i, g in enumerate(groups, 1):
        g["n"] = i
        sts = {s["status"] for s in g["stops"]}
        g["status"] = "confirmed" if sts == {"confirmed"} else ("pencilled" if "confirmed" not in sts else "mixed")

    # ---- map extent from the stops, padded, with a fixed minimum view of UK + Ireland
    lats = [g["lat"] for g in groups] + [51.3, 55.4]
    lngs = [g["lng"] for g in groups] + [-10.3, -0.3]
    for f in data.get("ferries", []):
        lats += [f["from"][0], f["to"][0]]; lngs += [f["from"][1], f["to"][1]]
    lat0, lat1 = min(lats) - 0.3, max(lats) + 0.5
    lng0, lng1 = min(lngs) - 0.5, max(lngs) + 1.9   # room for labels on the east side
    k = math.cos(math.radians((lat0 + lat1) / 2))
    P = lambda lat, lng: ((lng - lng0) * k, lat - lat0)
    mw, mh = (lng1 - lng0) * k, lat1 - lat0

    W = 9.0                      # inches; 180 dpi -> 1620 px wide
    map_h = W * mh / mw
    n_rows = len(stops)
    footer = data.get("footer", [])
    head_h, list_h, foot_h = 2.05, 0.62 * n_rows + 0.55, 0.42 * len(footer) + 0.75
    H = head_h + map_h + list_h + foot_h
    fig = plt.figure(figsize=(W, H), dpi=180, facecolor=PAPER)

    # ---- header
    hx = 0.55 / W
    top = 1 - 0.0
    fig.add_artist(plt.Line2D([0, 1], [1 - 0.06 / H, 1 - 0.06 / H], color=INK, lw=9, transform=fig.transFigure))
    fig.text(hx, 1 - 0.62 / H, data.get("band", "").upper(), fontsize=19, family=SEMI, color=ACC, va="baseline")
    fig.text(hx, 1 - 1.38 / H, data.get("title", "Tour"), fontsize=44, family=RYE, color=INK, va="baseline")
    upd = data.get("updated")
    sub = "Tour map so far" + (f" · updated {fdate(upd).strftime('%-d %b %Y')}" if upd else "")
    fig.text(hx, 1 - 1.80 / H, sub, fontsize=17, family=REG, color=MUTED, va="baseline")

    # ---- map
    ax = fig.add_axes([0, (list_h + foot_h) / H, 1, map_h / H])
    ax.set_xlim(0, mw); ax.set_ylim(0, mh); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), mw, mh, color=SEA, zorder=0))
    for shp in coast["shapes"]:
        for ring in shp["rings"]:
            xy = [P(y, x) for x, y in ring]
            ax.add_patch(Polygon(xy, closed=True, fc=LAND, ec=BORDER, lw=0.9, zorder=1, joinstyle="round"))

    for p in data.get("places", []):
        x, y = P(p["lat"], p["lng"])
        ax.plot(x, y, "o", ms=4.5, color=MUTED, zorder=3)
        left = p.get("side") == "left"
        ax.text(x - 0.07 if left else x + 0.07, y - 0.02, p["name"], fontsize=13, family=REG, color=MUTED,
                ha="right" if left else "left", va="center", zorder=3)

    for f in data.get("ferries", []):
        (a, b), (c, d) = f["from"], f["to"]
        x0, y0 = P(a, b); x1, y1 = P(c, d)
        ax.plot([x0, x1], [y0, y1], ls=(0, (4, 3)), color=ACC, lw=2.2, zorder=2, solid_capstyle="round")
        below = f.get("label_pos") == "below"
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + (-0.09 if below else 0.09), f.get("label", ""), fontsize=12.5,
                family=SEMI, color=ACC, ha="center", va="top" if below else "bottom", zorder=4,
                path_effects=[pe.withStroke(linewidth=4, foreground=SEA)])

    # route between towns in date order (England / within-country legs only)
    seq = []
    for s in stops:
        g = next(g for g in groups if s in g["stops"])
        if not seq or seq[-1] is not g:
            seq.append(g)
    for g0, g1 in zip(seq, seq[1:]):
        if abs(g0["lng"] - g1["lng"]) > 3:      # sea crossings are shown as ferries instead
            continue
        x0, y0 = P(g0["lat"], g0["lng"]); x1, y1 = P(g1["lat"], g1["lng"])
        ax.plot([x0, x1], [y0, y1], color=INK, lw=1.6, alpha=0.55, zorder=4, ls=(0, (1, 2.2)), dash_capstyle="round")

    r = 0.165
    for g in groups:
        x, y = P(g["lat"], g["lng"])
        col = STATUS.get(g["status"], STATUS["confirmed"])[0] if g["status"] != "mixed" else STATUS["confirmed"][0]
        ax.add_patch(Circle((x, y), r * 1.18, fc="white", ec="none", zorder=5))
        ax.add_patch(Circle((x, y), r, fc=col, ec="white", lw=2, zorder=6))
        ax.text(x, y - 0.006, str(g["n"]), fontsize=15, family=BOLD, color="white", ha="center", va="center", zorder=7)
        side = g.get("label_side") or ("left" if g["lng"] < -7 else "right")
        for s in g["stops"]:
            side = s.get("label_side", side)
        dx = r * 1.45 if side == "right" else -r * 1.45
        ax.text(x + dx, y, g["town"], fontsize=15.5, family=SEMI, color=INK, ha="left" if side == "right" else "right",
                va="center", zorder=7, path_effects=[pe.withStroke(linewidth=5, foreground=LAND)])

    # ---- list of dates
    lax = fig.add_axes([0, foot_h / H, 1, list_h / H]); lax.axis("off")
    lax.set_xlim(0, W); lax.set_ylim(0, list_h)
    y = list_h - 0.45
    lax.text(0.55, y + 0.05, "Dates", fontsize=20, family=BOLD, color=INK, va="baseline")
    y -= 0.62
    for s in stops:
        g = next(g for g in groups if s in g["stops"])
        col, lab = STATUS.get(s["status"], STATUS["confirmed"])
        lax.add_patch(Circle((0.78, y + 0.1), 0.2, fc=col, ec="none"))
        lax.text(0.78, y + 0.095, str(g["n"]), fontsize=13, family=BOLD, color="white", ha="center", va="center")
        lax.text(1.18, y + 0.02, day_label(s["date"], s.get("end")), fontsize=16, family=BOLD, color=INK, va="baseline")
        place = s["venue"] if not s.get("town") or s["town"].lower() in s["venue"].lower() else f"{s['venue']}, {s['town']}"
        lax.text(3.55, y + 0.02, place, fontsize=16, family=REG, color=INK, va="baseline")
        if s["status"] != "confirmed":
            lax.text(W - 0.55, y + 0.02, lab, fontsize=13.5, family=SEMI, color=col, ha="right", va="baseline")
        lax.plot([0.55, W - 0.55], [y - 0.2, y - 0.2], color=LINE, lw=1)
        y -= 0.62

    # ---- footer
    fax = fig.add_axes([0, 0, 1, foot_h / H]); fax.axis("off"); fax.set_xlim(0, W); fax.set_ylim(0, foot_h)
    fy = foot_h - 0.42
    for line in footer:
        fax.text(0.55, fy, line, fontsize=15, family=REG, color=MUTED, va="baseline"); fy -= 0.42
    lx = 0.55
    for key in ("confirmed", "pencilled"):
        col, lab = STATUS[key]
        fax.add_patch(Circle((lx + 0.1, 0.33), 0.1, fc=col, ec="none"))
        fax.text(lx + 0.3, 0.27, lab, fontsize=13.5, family=SEMI, color=INK, va="baseline"); lx += 2.0
    if data.get("ferries"):
        fax.plot([lx, lx + 0.45], [0.33, 0.33], ls=(0, (4, 3)), color=ACC, lw=2.2)
        fax.text(lx + 0.6, 0.27, "Planned ferry", fontsize=13.5, family=SEMI, color=INK, va="baseline")

    fig.savefig(out, dpi=180, facecolor=PAPER)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
