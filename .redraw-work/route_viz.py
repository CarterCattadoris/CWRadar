"""SVG views of the CWRadar board for routing review (no external deps; pcbnew only).

render(board, (x0, y0, x1, y1), highlight_uuids=set(), title="", airwires=True) -> svg text
Coordinates: board-local mm (origin = top-left of Edge.Cuts), y down.
"""
import collections
import html
import math

import pcbnew

mm = pcbnew.ToMM
LAYER_COL = {"F.Cu": "#d0463c", "B.Cu": "#3c78d0", "In1.Cu": "#7fbf7f", "In2.Cu": "#bfbf3f"}
HIL = {"F.Cu": "#ff2d2d", "B.Cu": "#1e90ff"}


def origin(B):
    bb = B.GetBoardEdgesBoundingBox()
    return mm(bb.GetX()), mm(bb.GetY())


def _poly_path(chain, OX, OY):
    n = chain.PointCount()
    if n < 2:
        return ""
    pts = [chain.CPoint(i) for i in range(n)]
    return "M" + " L".join(f"{mm(p.x) - OX:.3f},{mm(p.y) - OY:.3f}" for p in pts) + " Z"


def render(B, box, highlight=frozenset(), title="", airwires=True, scale=40, show_refs=True, nets_label=True,
           dim_other=True, extra=""):
    OX, OY = origin(B)
    x0, y0, x1, y1 = box
    W, H = (x1 - x0) * scale, (y1 - y0) * scale
    inside = lambda x, y, m=0: x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" width="{W:.0f}" '
           f'height="{H:.0f}" style="background:#0d1a12">',
           f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#0d1a12"/>']
    # filled zones (outer layers), faint
    for z in B.Zones():
        if z.GetIsRuleArea():
            continue
        for lay in (pcbnew.B_Cu, pcbnew.F_Cu):
            if not z.IsOnLayer(lay) or not z.HasFilledPolysForLayer(lay):
                continue
            ps = z.GetFilledPolysList(lay)
            gnd = z.GetNetname() == "GND"
            col = "#1c3326" if gnd else ("#5a2a26" if lay == pcbnew.F_Cu else "#26385a")
            op = 0.55 if gnd else 0.7
            d = ""
            for i in range(ps.OutlineCount()):
                d += _poly_path(ps.Outline(i), OX, OY)
                for j in range(ps.HoleCount(i)):
                    d += _poly_path(ps.Hole(i, j), OX, OY)
            if d:
                out.append(f'<path d="{d}" fill="{col}" fill-opacity="{op}" fill-rule="evenodd"/>')
    # outlines of highlighted (new) zones
    for z in B.Zones():
        if z.m_Uuid.AsString() not in highlight:
            continue
        lay = "F.Cu" if z.IsOnLayer(pcbnew.F_Cu) else "B.Cu"
        o = z.Outline()
        pts = [o.CVertex(i) for i in range(o.TotalVertices())]
        d = "M" + " L".join(f"{mm(p.x) - OX:.3f},{mm(p.y) - OY:.3f}" for p in pts) + " Z"
        tip = html.escape(f"new zone {z.GetNetname()} {lay} prio {z.GetAssignedPriority()}")
        out.append(f'<path d="{d}" fill="{HIL[lay]}" fill-opacity="0.10" stroke="{HIL[lay]}" stroke-width="0.08" '
                   f'stroke-dasharray="0.3 0.2"><title>{tip}</title></path>')
    # tracks
    hl_net = collections.Counter()
    for t in B.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        s, e = t.GetStart(), t.GetEnd()
        a = (mm(s.x) - OX, mm(s.y) - OY)
        b = (mm(e.x) - OX, mm(e.y) - OY)
        if not (inside(*a, 3) or inside(*b, 3)):
            continue
        lay = t.GetLayerName()
        hl = t.m_Uuid.AsString() in highlight
        if hl:
            hl_net[t.GetNetname()] += 1
        col = HIL.get(lay, "#fff") if hl else LAYER_COL.get(lay, "#888")
        op = 1.0 if hl or not dim_other else 0.45
        w = mm(t.GetWidth())
        tip = html.escape(f"{t.GetNetname()} {lay} w{w:.3f}")
        if t.GetClass() == "PCB_ARC":
            m = t.GetMid()
            mid = (mm(m.x) - OX, mm(m.y) - OY)
            out.append(f'<path d="M{a[0]:.3f},{a[1]:.3f} Q{2 * mid[0] - (a[0] + b[0]) / 2:.3f},'
                       f'{2 * mid[1] - (a[1] + b[1]) / 2:.3f} {b[0]:.3f},{b[1]:.3f}" stroke="{col}" '
                       f'stroke-width="{w}" fill="none" stroke-linecap="round" opacity="{op}"><title>{tip}</title></path>')
        else:
            out.append(f'<line x1="{a[0]:.3f}" y1="{a[1]:.3f}" x2="{b[0]:.3f}" y2="{b[1]:.3f}" stroke="{col}" '
                       f'stroke-width="{w}" stroke-linecap="round" opacity="{op}"><title>{tip}</title></line>')
    # pads
    pads_by_net = collections.defaultdict(list)
    for f in B.GetFootprints():
        fx, fy = mm(f.GetX()) - OX, mm(f.GetY()) - OY
        if not inside(fx, fy, 8):
            continue
        for p in f.Pads():
            x, y = mm(p.GetX()) - OX, mm(p.GetY()) - OY
            if not inside(x, y, 1):
                continue
            sz = p.GetSize(pcbnew.F_Cu)
            w, h = mm(sz.x), mm(sz.y)
            ang = -p.GetOrientationDegrees()
            back = p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu)
            col = "#9a7a3a" if not back else "#5a6f9a"
            tip = html.escape(f"{f.GetReference()}.{p.GetNumber()} {p.GetNetname()}")
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                out.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{w / 2:.3f}" fill="{col}"><title>{tip}</title></circle>')
            else:
                out.append(f'<rect x="{x - w / 2:.3f}" y="{y - h / 2:.3f}" width="{w:.3f}" height="{h:.3f}" '
                           f'fill="{col}" transform="rotate({ang:.1f} {x:.3f} {y:.3f})"><title>{tip}</title></rect>')
            if p.GetNetname():
                pads_by_net[p.GetNetname()].append((x, y))
        if show_refs and inside(fx, fy):
            out.append(f'<text x="{fx:.2f}" y="{fy:.2f}" font-size="0.7" fill="#e8e8e8" opacity="0.75" '
                       f'text-anchor="middle" dominant-baseline="middle" font-family="monospace">'
                       f'{html.escape(f.GetReference())}</text>')
    # vias
    for v in B.GetTracks():
        if v.GetClass() != "PCB_VIA":
            continue
        x, y = mm(v.GetX()) - OX, mm(v.GetY()) - OY
        if not inside(x, y, 1):
            continue
        hl = v.m_Uuid.AsString() in highlight
        d = mm(v.GetWidth(pcbnew.F_Cu))
        col = "#ffd400" if hl else "#c8c8c8"
        out.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{d / 2:.3f}" fill="{col}" opacity="{1 if hl else 0.6}">'
                   f'<title>via {html.escape(v.GetNetname())}</title></circle>'
                   f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{mm(v.GetDrillValue()) / 2:.3f}" fill="#0d1a12"/>')
    if airwires:
        for n, pts in pads_by_net.items():
            if n == "GND" or len(pts) < 2:
                continue
            # MST over pad centres in view (rough ratsnest, ignores copper)
            inT, rest = [0], list(range(1, len(pts)))
            while rest:
                d, i, j = min((math.dist(pts[i], pts[j]), i, j) for i in inT for j in rest)
                if d > 0.05:
                    out.append(f'<line x1="{pts[i][0]:.3f}" y1="{pts[i][1]:.3f}" x2="{pts[j][0]:.3f}" '
                               f'y2="{pts[j][1]:.3f}" stroke="#ffffff" stroke-width="0.04" opacity="0.35"/>')
                inT.append(j)
                rest.remove(j)
    out.append(extra)
    if title:
        out.append(f'<text x="{x0 + 0.3}" y="{y0 + 0.9}" font-size="0.8" fill="#fff" font-family="sans-serif">'
                   f'{html.escape(title)}</text>')
    out.append("</svg>")
    return "\n".join(out), hl_net
