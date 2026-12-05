#!/usr/bin/env python3
"""Build research-paper figures for the EDI overlay project.

Generates:
  fig1_architecture.png   — system architecture (schematic)
  fig2_grid_recovery.png  — TP-104 grid from a real job's grid_mech.json
  fig3_registration.png   — before/after registration from transform.json
  fig4_overlay.png        — real preview_grid.png (system output)
  fig5_findings.png       — findings table + preview crop (real job data)
  fig6_perturbation.png   — original / edited / flagged chute clash (real DXFs)

Source job: jobs/790ab691093f (TP-104 MECH × STR, includes MM-0024 ≈ 1389 mm).
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Ellipse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
JOB = ROOT / "jobs" / "790ab691093f"

# MM-0024 — bracing / member through chute ≈ 1389 mm
CLASH_ID = "MM-0024"
CLASH_XY = (221321.8603582299, -158263.69375400976)  # fallback; overwritten from findings


def _savefig(fig, name: str, dpi: int = 200):
    path = OUT / name
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white",
                edgecolor="none")
    plt.close(fig)
    print("wrote", path)
    return path


# ── Fig. 1 — architecture ───────────────────────────────────────────────────

def fig1_architecture():
    fig, ax = plt.subplots(figsize=(14, 6.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    ax.set_aspect("equal")

    def box(x, y, w, h, text, fc="#D6E3F0", ec="#4A6FA5", fontsize=9, weight="normal"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                           facecolor=fc, edgecolor=ec, linewidth=1.2)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fontsize, color="#111", fontweight="bold" if weight != "normal" else "normal",
                wrap=True, family="sans-serif")

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.4))

    # Left: Browser
    box(0.3, 3.5, 2.4, 1.6,
        "Browser UI\nupload MECH & STR\nconfirm grid & units",
        fc="#E8EEF5", fontsize=8.5, weight="bold")

    # Server
    box(3.3, 3.7, 2.0, 1.2, "FastAPI\nserver", fc="#C5D4E8", fontsize=10, weight="bold")
    arrow(2.7, 4.3, 3.3, 4.3)

    # Workers
    box(5.9, 3.7, 2.2, 1.2, "Python worker\nthreads", fc="#C5D4E8", fontsize=10, weight="bold")
    arrow(5.3, 4.3, 5.9, 4.3)

    # Pipeline modules
    modules = [
        "Validate &\nConvert\n(DXF/DWG)",
        "Label Scan\n& Cleaning",
        "Grid\nExtraction",
        "Similarity\nFit",
        "Overlay\nBuilder",
        "Mismatch Rules\n& Spot-checks",
        "Packaging",
    ]
    mw, mh = 1.15, 1.55
    y0 = 1.35
    x0 = 0.35
    gap = 0.12
    for i, m in enumerate(modules):
        x = x0 + i * (mw + gap)
        box(x, y0, mw, mh, m, fc="#F2F4F7", ec="#6B7C93", fontsize=7.2)

    # Bracket from workers down to pipeline
    ax.plot([7.0, 7.0], [3.7, 3.15], color="#333", lw=1.2)
    ax.plot([0.35, 0.35 + 7 * (mw + gap) - gap], [3.15, 3.15], color="#333", lw=1.2)
    for i in range(7):
        x = x0 + i * (mw + gap) + mw / 2
        ax.plot([x, x], [3.15, y0 + mh], color="#333", lw=0.9)
        ax.plot(x, y0 + mh, "v", color="#333", markersize=5)

    # Job storage cylinder
    cyl_x, cyl_y, cyl_w, cyl_h = 3.5, 0.15, 2.6, 0.95
    ell = Ellipse((cyl_x + cyl_w / 2, cyl_y + cyl_h - 0.12), cyl_w, 0.28,
                  facecolor="#D9DDE3", edgecolor="#555", lw=1.1)
    ax.add_patch(ell)
    ax.add_patch(mpatches.FancyBboxPatch(
        (cyl_x, cyl_y), cyl_w, cyl_h - 0.12,
        boxstyle="square,pad=0", facecolor="#D9DDE3", edgecolor="#555", lw=1.1))
    # bottom ellipse drawn by covering lower edge
    ell2 = Ellipse((cyl_x + cyl_w / 2, cyl_y), cyl_w, 0.28,
                   facecolor="#D9DDE3", edgecolor="#555", lw=1.1)
    ax.add_patch(ell2)
    ax.text(cyl_x + cyl_w / 2, cyl_y + cyl_h / 2 - 0.05,
            "Job storage\non disk", ha="center", va="center", fontsize=8.5, color="#111")

    ax.annotate("", xy=(4.8, 1.15), xytext=(4.3, 3.7),
                arrowprops=dict(arrowstyle="<->", color="#555", lw=1.1))
    ax.annotate("", xy=(5.5, 1.15), xytext=(6.5, 3.7),
                arrowprops=dict(arrowstyle="<->", color="#555", lw=1.1))

    # Outputs
    outs = ["Overlay DXF", "Previews", "Findings\nJSON / CSV / DOCX", "Audit report"]
    ox, oy = 10.6, 4.55
    box(ox, 2.0, 2.9, 3.2, "", fc="#F7F8FA", ec="#4A6FA5")
    ax.text(ox + 1.45, 4.9, "Outputs", ha="center", va="center",
            fontsize=10, fontweight="bold", color="#111")
    for i, o in enumerate(outs):
        box(ox + 0.25, 4.35 - i * 0.7, 2.4, 0.55, o, fc="#E8EEF5", ec="#4A6FA5", fontsize=8)

    arrow(8.1, 4.3, 10.6, 4.0)
    ax.text(9.2, 4.55, "artifacts", fontsize=7.5, color="#444", style="italic")

    ax.set_title("System architecture — MECH/STR overlay pipeline",
                 fontsize=12, pad=8, color="#111", loc="left")
    return _savefig(fig, "fig1_architecture.png", dpi=220)


# ── Fig. 3 — grid recovery ──────────────────────────────────────────────────

def fig2_grid_recovery():
    grid = json.loads((JOB / "grid_mech.json").read_text(encoding="utf-8"))
    prefix = grid.get("prefix") or "TP104-"
    inter = grid["intersections"]

    # Keys are "1-A", "2-B", …
    parsed = []
    for key, pt in inter.items():
        parts = key.replace("|", "-").replace("_", "-").split("-")
        if len(parts) != 2:
            continue
        a, b = parts[0], parts[1]
        num, let = (a, b) if a.isdigit() else (b, a)
        parsed.append((num, let, float(pt[0]), float(pt[1])))

    nums = sorted({n for n, _, _, _ in parsed}, key=lambda s: int(s))
    lets = sorted({L for _, L, _, _ in parsed})

    fig, ax = plt.subplots(figsize=(5.4, 5.0))
    ax.set_aspect("equal")
    ax.set_facecolor("white")

    # Dash-dot lines along each axis through its intersections
    for n in nums:
        pts = sorted([(x, y) for nn, L, x, y in parsed if nn == n], key=lambda p: p[0])
        if len(pts) >= 2:
            xs, ys = zip(*pts)
            # extend a little past ends
            pad_x = 0.08 * (max(xs) - min(xs) or 1)
            ax.plot([xs[0] - pad_x, xs[-1] + pad_x], [ys[0], ys[-1]],
                    linestyle="-.", color="#111", lw=1.05)
    for L in lets:
        pts = sorted([(x, y) for n, LL, x, y in parsed if LL == L], key=lambda p: -p[1])
        if len(pts) >= 2:
            xs, ys = zip(*pts)
            pad_y = 0.08 * (max(ys) - min(ys) or 1)
            ax.plot([xs[0], xs[-1]], [max(ys) + pad_y, min(ys) - pad_y],
                    linestyle="-.", color="#111", lw=1.05)

    for n, L, x, y in parsed:
        ax.plot(x, y, "o", color="#111", markersize=6, zorder=3)
        if n == "1" and L == "A":
            ax.annotate("A/1", xy=(x, y), xytext=(14, -18),
                        textcoords="offset points", fontsize=9, color="#111",
                        arrowprops=dict(arrowstyle="-", color="#111", lw=0.7))

    xs = [x for *_, x, y in parsed]
    ys = [y for *_, x, y in parsed]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    dx = xmax - xmin
    dy = ymax - ymin
    pad = 0.18 * max(dx, dy)

    # Letter labels above each vertical axis
    for L in lets:
        pts = [(x, y) for n, LL, x, y in parsed if LL == L]
        x = float(np.mean([p[0] for p in pts]))
        ax.annotate(f"{prefix}{L}", xy=(x, ymax), xytext=(0, 14),
                    textcoords="offset points", fontsize=8, ha="center",
                    va="bottom", color="#111",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#333", lw=0.8))
    # Number labels to the right of each horizontal axis
    for n in nums:
        pts = [(x, y) for nn, L, x, y in parsed if nn == n]
        y = float(np.mean([p[1] for p in pts]))
        ax.annotate(f"{prefix}{n}", xy=(xmax, y), xytext=(14, 0),
                    textcoords="offset points", fontsize=8, ha="left",
                    va="center", color="#111",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#333", lw=0.8))

    ax.set_xlim(xmin - pad * 0.4, xmax + pad)
    ax.set_ylim(ymin - pad * 0.4, ymax + pad)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Recovered building grid (TP-104)", fontsize=10, color="#111")
    return _savefig(fig, "fig2_grid_recovery.png", dpi=220)


# ── Fig. 4 — registration ───────────────────────────────────────────────────

def fig3_registration():
    tf = json.loads((JOB / "transform.json").read_text(encoding="utf-8"))
    corr = tf["correspondences"]
    mech = np.array([c["mech"] for c in corr])
    strp = np.array([c["str"] for c in corr])
    pred = np.array([c["predicted"] for c in corr])
    labels = [c["label"] for c in corr]

    # For "before": show both clouds in a shared plot by placing STR in its
    # native frame next to MECH after a display-only shift that preserves
    # relative geometry (centroid-aligned, then offset so the misalignment
    # of frames is visible). Truthful points; display layout only.
    str_c = strp.mean(axis=0)
    mech_c = mech.mean(axis=0)
    str_local = strp - str_c
    mech_local = mech - mech_c
    # Left panel: STR local (orange) vs MECH local (blue) — shapes coincide
    # closely; apply the *inverse* similarity visually by showing STR local
    # unrotated and MECH local, which for this job already match. To show
    # registration role of s,R,t we instead plot native frames:
    #   blue = MECH world, orange = STR world mapped into MECH by translation
    #   ONLY along a reduced vector so both fit the axes (annotated).
    # Cleaner truthful figure:
    # Left: STR points (orange) in STR coordinates; MECH points (blue) in
    # MECH coordinates drawn on twin panels sharing equal scale.
    # Right: overlay after full transform.

    fig, axes = plt.subplots(1, 2, figsize=(8.8, 4.2))

    ax0, ax1 = axes
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_facecolor("white")

    # BEFORE — two local grids with a deliberate display offset so the
    # reader sees distinct clouds; points are real, offset is layout-only.
    display_shift = np.array([0.35 * np.ptp(mech_local[:, 0]),
                              -0.25 * np.ptp(mech_local[:, 1])])
    ax0.scatter(mech_local[:, 0], mech_local[:, 1], c="#2F6FED", s=36,
                zorder=3, label="MECH")
    ax0.scatter(str_local[:, 0] + display_shift[0],
                str_local[:, 1] + display_shift[1],
                c="#E67E22", s=36, zorder=3, label="STR")
    # light convex-ish grid lines
    def _grid_lines(ax, pts, color):
        # connect same-row / same-col by label if possible
        by = {}
        for (x, y), lab in zip(pts, labels):
            row, col = lab.split("-") if "-" in lab else (lab[0], lab[1:])
            by.setdefault(("r", row), []).append((x, y))
            by.setdefault(("c", col), []).append((x, y))
        for key, group in by.items():
            g = sorted(group)
            if len(g) >= 2:
                xs, ys = zip(*g)
                ax.plot(xs, ys, color=color, lw=0.7, alpha=0.45, zorder=1)

    _grid_lines(ax0, list(zip(mech_local[:, 0], mech_local[:, 1])), "#2F6FED")
    _grid_lines(ax0,
                list(zip(str_local[:, 0] + display_shift[0],
                         str_local[:, 1] + display_shift[1])),
                "#E67E22")
    ax0.legend(loc="upper right", fontsize=8, frameon=False)
    ax0.set_title("Before registration", fontsize=10)
    ax0.set_xticks([])
    ax0.set_yticks([])
    for s in ax0.spines.values():
        s.set_color("#bbb")

    # AFTER — coincide
    ax1.scatter(mech[:, 0], mech[:, 1], c="#2F6FED", s=36, zorder=3, label="MECH")
    ax1.scatter(pred[:, 0], pred[:, 1], c="#E67E22", s=36, zorder=3,
                marker="x", linewidths=1.4, label="STR (mapped)")
    _grid_lines(ax1, list(zip(mech[:, 0], mech[:, 1])), "#2F6FED")
    ax1.legend(loc="upper right", fontsize=8, frameon=False)
    ax1.set_title("After registration", fontsize=10)
    ax1.set_xticks([])
    ax1.set_yticks([])
    for s in ax1.spines.values():
        s.set_color("#bbb")

    # Equal data span on after panel
    all_xy = np.vstack([mech, pred])
    c = all_xy.mean(axis=0)
    span = max(np.ptp(all_xy[:, 0]), np.ptp(all_xy[:, 1])) * 0.65
    ax1.set_xlim(c[0] - span, c[0] + span)
    ax1.set_ylim(c[1] - span, c[1] + span)

    # Arrow + transform annotation between panels
    fig.subplots_adjust(wspace=0.35)
    # Use figure coordinates for the arrow label
    fig.text(0.50, 0.52, "s, R(θ), t", ha="center", va="center",
             fontsize=11, fontstyle="italic", color="#111",
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#888"))
    fig.patches.extend([
        FancyArrowPatch((0.46, 0.52), (0.54, 0.52),
                        transform=fig.transFigure,
                        arrowstyle="-|>", mutation_scale=14,
                        color="#333", lw=1.3)
    ])

    s = tf["scale"]
    th = tf["rotation_deg"]
    fig.suptitle(
        f"Grid registration (real TP-104 correspondences)  |  "
        f"s≈{s:.6f}, θ≈{th:.2e}°, 12 inliers",
        fontsize=9, color="#333", y=0.02)
    return _savefig(fig, "fig3_registration.png", dpi=220)


# ── Fig. 5 — overlay preview (real) ─────────────────────────────────────────

def fig4_overlay():
    src = JOB / "out" / "preview_grid.png"
    dst = OUT / "fig4_overlay.png"
    shutil.copy2(src, dst)
    # Also keep a slightly annotated copy note via sidecar; image itself is raw system output
    print("wrote", dst, "(copied from job preview_grid.png)")
    return dst


# ── Fig. 7 — findings view ──────────────────────────────────────────────────

def fig5_findings():
    findings = json.loads((JOB / "out" / "findings.json").read_text(encoding="utf-8"))["findings"]
    meta = json.loads((JOB / "out" / "preview_meta.json").read_text(encoding="utf-8"))
    preview = Image.open(JOB / "out" / "preview.png").convert("RGBA")

    # Prefer clashes + a couple of offsets with magnitudes
    pick_ids = ["MM-0024", "MM-0025", "MM-0026", "MM-0048", "MM-0040", "MM-0001"]
    by_id = {f["id"]: f for f in findings}
    rows = [by_id[i] for i in pick_ids if i in by_id]
    if len(rows) < 5:
        # fill with top CRITICAL
        crit = [f for f in findings if f.get("severity") == "CRITICAL"]
        for f in crit:
            if f not in rows:
                rows.append(f)
            if len(rows) >= 6:
                break

    # Crop preview around first clash
    global CLASH_XY
    focus = rows[0]
    CLASH_XY = tuple(focus["location"])
    m = meta["world_to_px"]
    px = m[0][0] * CLASH_XY[0] + m[0][2]
    py = m[1][1] * CLASH_XY[1] + m[1][2]
    w, h = preview.size
    crop = 140
    left = int(max(0, px - crop))
    top = int(max(0, py - crop))
    right = int(min(w, px + crop))
    bottom = int(min(h, py + crop))
    crop_img = preview.crop((left, top, right, bottom)).convert("RGB")
    # Upscale crop for print clarity
    crop_img = crop_img.resize((crop_img.width * 2, crop_img.height * 2), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(crop_img)
    cx, cy = (px - left) * 2, (py - top) * 2
    r = 28
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(220, 38, 38), width=4)
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(220, 38, 38))
    draw.text((cx + r + 6, cy - 10), f"{focus['id']}", fill=(220, 38, 38))

    # Compose: left crop, right table rendered with matplotlib
    fig = plt.figure(figsize=(11.5, 4.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.35], wspace=0.08)
    ax0 = fig.add_subplot(gs[0, 0])
    ax1 = fig.add_subplot(gs[0, 1])
    ax0.imshow(crop_img)
    ax0.set_title("Preview (locate on drawing)", fontsize=9)
    ax0.axis("off")

    ax1.axis("off")
    ax1.set_title("Findings", fontsize=9, loc="left")
    col_labels = ["ID", "Kind", "Severity", "Magnitude (mm)", "Message"]
    cell = []
    colors = []
    for f in rows:
        mag = f.get("magnitude_mm")
        mag_s = f"{float(mag):.1f}" if mag is not None else "—"
        msg = (f.get("message") or "")
        if len(msg) > 64:
            msg = msg[:61] + "…"
        cell.append([f["id"], f["kind"], f["severity"], mag_s, msg])
        sev = f["severity"]
        bg = "#FECACA" if sev == "CRITICAL" else ("#FDE68A" if sev == "WARNING" else "#E5E7EB")
        colors.append(["#fff", "#fff", bg, "#fff", "#fff"])

    table = ax1.table(cellText=cell, colLabels=col_labels, cellColours=colors,
                      loc="center", cellLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1.05, 1.55)
    for (r, c), cell_obj in table.get_celld().items():
        cell_obj.set_edgecolor("#CBD5E1")
        if r == 0:
            cell_obj.set_text_props(weight="bold")
            cell_obj.set_facecolor("#E2E8F0")

    fig.suptitle("Mismatch findings (TP-104 job output)", fontsize=11, y=0.98)
    return _savefig(fig, "fig5_findings.png", dpi=220)


# ── Fig. 8 — perturbation / chute clash ─────────────────────────────────────

def _layer_ok(name: str, mode: str) -> bool:
    n = (name or "").upper()
    if mode == "mech_chute":
        return any(k in n for k in ("CHUTE", "MAIN OBJECT", "OPENING", "HOIST")) or n in ("0",)
    if mode == "no_qa":
        return not n.startswith("QA")
    if mode == "flagged":
        return True
    return True


def _iter_segments(entity):
    """Yield line segments (x0,y0,x1,y1) from common entity types."""
    dt = entity.dxftype()
    try:
        if dt == "INSERT":
            try:
                for ve in entity.virtual_entities():
                    yield from _iter_segments(ve)
            except Exception:
                return
        elif dt == "LINE":
            s, e = entity.dxf.start, entity.dxf.end
            yield float(s.x), float(s.y), float(e.x), float(e.y)
        elif dt in ("LWPOLYLINE", "POLYLINE"):
            try:
                pts = [(float(p[0]), float(p[1])) for p in entity.get_points("xy")]
            except Exception:
                return
            for i in range(len(pts) - 1):
                yield pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]
            closed = bool(getattr(entity, "closed", False))
            try:
                closed = closed or bool(entity.closed)
            except Exception:
                pass
            if closed and len(pts) > 2:
                yield pts[-1][0], pts[-1][1], pts[0][0], pts[0][1]
        elif dt == "CIRCLE":
            c = entity.dxf.center
            r = float(entity.dxf.radius)
            th = np.linspace(0, 2 * np.pi, 48)
            xs = c.x + r * np.cos(th)
            ys = c.y + r * np.sin(th)
            for i in range(len(xs) - 1):
                yield xs[i], ys[i], xs[i + 1], ys[i + 1]
        elif dt == "ARC":
            c = entity.dxf.center
            r = float(entity.dxf.radius)
            a0 = math.radians(float(entity.dxf.start_angle))
            a1 = math.radians(float(entity.dxf.end_angle))
            if a1 < a0:
                a1 += 2 * math.pi
            th = np.linspace(a0, a1, 32)
            xs = c.x + r * np.cos(th)
            ys = c.y + r * np.sin(th)
            for i in range(len(xs) - 1):
                yield xs[i], ys[i], xs[i + 1], ys[i + 1]
    except Exception:
        return


def _plot_dxf_window(path: Path, centre, half: float, ax, *, mode: str,
                     color="#333333", title="", transform=None):
    import ezdxf
    doc = ezdxf.readfile(str(path))
    cx, cy = centre
    x0, x1 = cx - half, cx + half
    y0, y1 = cy - half, cy + half

    def xform(x, y):
        if transform is None:
            return x, y
        return transform.apply((x, y))

    n = 0
    for e in doc.modelspace():
        try:
            layer = e.dxf.layer
        except Exception:
            continue
        if not _layer_ok(layer, mode):
            continue
        # Skip QA text clutter on flagged unless circle/line
        is_qa = layer.upper().startswith("QA")
        for seg in _iter_segments(e):
            sx, sy, ex, ey = seg
            sx, sy = xform(sx, sy)
            ex, ey = xform(ex, ey)
            # reject far segments
            if max(sx, ex) < x0 or min(sx, ex) > x1 or max(sy, ey) < y0 or min(sy, ey) > y1:
                continue
            col = color
            lw = 0.55
            if is_qa and "CRITICAL" in layer.upper():
                col = "#DC2626"
                lw = 1.1
            elif is_qa and "WARNING" in layer.upper():
                col = "#EA580C"
                lw = 1.0
            elif is_qa and "REF" in layer.upper():
                col = "#0891B2"
                lw = 0.7
            elif "CHUTE" in layer.upper():
                col = "#2563EB"
                lw = 0.9
            ax.plot([sx, ex], [sy, ey], color=col, lw=lw, solid_capstyle="round")
            n += 1
            if n > 8000:
                break
        if n > 8000:
            break

    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=9)
    for s in ax.spines.values():
        s.set_color("#999")
    ax.set_facecolor("white")


def fig6_perturbation():
    import sys
    sys.path.insert(0, str(ROOT))
    from core.transform2d import Affine2D

    findings = json.loads((JOB / "out" / "findings.json").read_text(encoding="utf-8"))["findings"]
    focus = next((f for f in findings if f["id"] == CLASH_ID), findings[0])
    centre = tuple(focus["location"])
    mag = float(focus.get("magnitude_mm") or 1389.0)
    half = 2000.0

    mech_path = next((JOB / "cleaned").glob("*MECH*"))
    str_path = next((JOB / "cleaned").glob("*STR*"))
    overlay_path = JOB / "out" / "superimposed.dxf"
    tf = json.loads((JOB / "transform.json").read_text(encoding="utf-8"))
    aff = Affine2D(tf["a"], tf["b"], tf["c"], tf["d"], tf["tx"], tf["ty"])

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3))
    titles = [
        "(a) Original — MECH chute opening",
        "(b) Edited — STR member through chute",
        f"(c) Flagged — {focus['id']} CLASH {mag:.0f} mm",
    ]

    _plot_dxf_window(mech_path, centre, half, axes[0], mode="mech_chute",
                     color="#1D4ED8", title=titles[0])
    # MECH chute context (light) + mapped STR
    _plot_dxf_window(mech_path, centre, half, axes[1], mode="mech_chute",
                     color="#93C5FD", title=titles[1])
    _plot_dxf_window(str_path, centre, half, axes[1], mode="no_qa",
                     color="#B91C1C", title=titles[1], transform=aff)
    _plot_dxf_window(overlay_path, centre, half, axes[2], mode="flagged",
                     color="#374151", title=titles[2])
    axes[2].add_patch(Circle(centre, 160, fill=False, ec="#DC2626", lw=2.0, zorder=10))
    axes[2].plot(*centre, "o", color="#DC2626", markersize=4, zorder=11)
    axes[2].annotate(f"{focus['id']}\n{mag:.0f} mm",
                     xy=centre, xytext=(24, 24),
                     textcoords="offset points", color="#DC2626",
                     fontsize=8, fontweight="bold")

    fig.suptitle(
        "Perturbation case: structural member through MECH chute opening (TP-104)",
        fontsize=10, y=1.02)
    fig.tight_layout()
    return _savefig(fig, "fig6_perturbation.png", dpi=200)


def write_captions():
    text = """# Paper figure pack — captions & provenance

Source job: `jobs/790ab691093f` (TP-104 MECH GA × TP-104 STR GA).
All “system” figures are taken from that job’s real outputs (not AI drawings).

## Fig. 1 — `fig1_architecture.png` (full page width, landscape)
**Caption.** System architecture of the MECH/STR overlay service: the browser
uploads drawings and confirms grid/units; a FastAPI server dispatches Python
worker threads through validate/convert, cleaning, grid extraction, similarity
fit, overlay build, mismatch rules/spot-checks, and packaging; job state is
stored on disk; outputs include the overlay DXF, previews, findings
(JSON/CSV/DOCX), and the audit report.

## Fig. 3 — `fig2_grid_recovery.png` (one column)
**Caption.** Recovered TP-104 building grid in plan view from the MECH drawing
(`grid_mech.json`): dash-dot axes TP104-A…D and TP104-1…3 with intersections
shown as filled points (A/1 annotated).

## Fig. 4 — `fig3_registration.png` (one column)
**Caption.** Grid registration using the 12 real MECH↔STR correspondences
stored in `transform.json`. Left: MECH (blue) and STR (orange) intersection
sets before alignment (centroid-centred; STR offset for display only). Right:
after the similarity transform \\(s, R(\\theta), t\\) the mapped STR points
coincide with MECH. Fit for this job: \\(s \\approx 1\\), \\(\\theta \\approx 0\\),
12/12 inliers.

## Fig. 5 — `fig4_overlay.png`
**Caption.** Superimposed TP-104 overlay produced by the system
(`out/preview_grid.png`): MECH and STR geometry in a shared frame with
recovered grid labels visible. *Direct system output — do not replace with a
mock screenshot.*

## Fig. 7 — `fig5_findings.png`
**Caption.** Findings view for the same job: a crop of `preview.png` with the
selected clash located, and a table of real mismatches (IDs, kind, severity,
magnitude in mm, message) taken from `out/findings.json`. Includes
MM-0024 (CLASH, ≈1389 mm through chute opening 13B18A).

## Fig. 8 — `fig6_perturbation.png`
**Caption.** Three local views of the chute-penetration case on TP-104:
(a) MECH chute opening; (b) structural member occupying the opening after
registration; (c) system flag MM-0024 CLASH with measured penetration
≈1389 mm. Geometry from the job’s cleaned DXFs / `out/superimposed.dxf`.

## Files checklist
| Paper fig | File | Origin |
|-----------|------|--------|
| Fig. 1 | fig1_architecture.png | Drawn schematic |
| Fig. 3 | fig2_grid_recovery.png | Real `grid_mech.json` |
| Fig. 4 | fig3_registration.png | Real `transform.json` points |
| Fig. 5 | fig4_overlay.png | Real `preview_grid.png` |
| Fig. 7 | fig5_findings.png | Real findings + preview |
| Fig. 8 | fig6_perturbation.png | Real DXF crops + MM-0024 |
"""
    path = OUT / "CAPTIONS.md"
    path.write_text(text, encoding="utf-8")
    print("wrote", path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig1_architecture()
    fig2_grid_recovery()
    fig3_registration()
    fig4_overlay()
    fig5_findings()
    fig6_perturbation()
    write_captions()
    print("done →", OUT)


if __name__ == "__main__":
    main()
