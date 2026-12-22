"""Small helpers for scripted CWRadar routing stages (KiCad 10 pcbnew).

Coordinates are board-local mm (origin = top-left of the Edge.Cuts bounding box), y down, matching
route_viz.py. Every item added is recorded in S.added (uuid strings) so the review site can highlight it.
"""
import json
import math

import pcbnew

mm, M = pcbnew.ToMM, pcbnew.FromMM


class Stage:
    def __init__(self, path_in):
        self.B = pcbnew.LoadBoard(path_in)
        bb = self.B.GetBoardEdgesBoundingBox()
        self.OX, self.OY = mm(bb.GetX()), mm(bb.GetY())
        self.added = []
        self.log = []          # (kind, net, layer, detail)
        self.nets = {str(k): v for k, v in self.B.GetNetsByName().items()}

    def P(self, x, y):
        return pcbnew.VECTOR2I(M(self.OX + x), M(self.OY + y))

    def net(self, name):
        n = self.nets.get(name)
        assert n is not None, f"no net {name}"
        return n

    def layer(self, name):
        return {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}[name]

    # ---------------------------------------------------------------- items
    def track(self, net, layer, pts, w):
        """Polyline; caller supplies 45-degree geometry."""
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if math.hypot(x2 - x1, y2 - y1) < 1e-4:
                continue
            t = pcbnew.PCB_TRACK(self.B)
            t.SetStart(self.P(x1, y1))
            t.SetEnd(self.P(x2, y2))
            t.SetWidth(M(w))
            t.SetLayer(self.layer(layer))
            t.SetNet(self.net(net))
            self.B.Add(t)
            self.added.append(t.m_Uuid.AsString())
        self.log.append(("track", net, layer, f"w{w} {len(pts) - 1} seg"))

    def via(self, net, x, y, d=0.6, drill=0.3):
        v = pcbnew.PCB_VIA(self.B)
        v.SetPosition(self.P(x, y))
        v.SetWidth(M(d))
        v.SetDrill(M(drill))
        v.SetNet(self.net(net))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        self.B.Add(v)
        self.added.append(v.m_Uuid.AsString())
        self.log.append(("via", net, "F-B", f"{d}/{drill}"))

    def vias(self, net, pts, **kw):
        for x, y in pts:
            self.via(net, x, y, **kw)

    def zone(self, net, layer, pts, prio, clearance=0.2, minw=0.25, name=""):
        z = pcbnew.ZONE(self.B)
        z.SetLayer(self.layer(layer))
        z.SetNet(self.net(net))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(M(clearance))
        z.SetMinThickness(M(minw))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        if name:
            z.SetZoneName(name)
        o = z.Outline()
        o.NewOutline()
        for x, y in pts:
            o.Append(M(self.OX + x), M(self.OY + y))
        self.B.Add(z)
        self.added.append(z.m_Uuid.AsString())
        self.log.append(("zone", net, layer, f"prio {prio}, {len(pts)} pts"))
        return z

    # ---------------------------------------------------------------- finish
    def fill(self):
        pcbnew.ZONE_FILLER(self.B).Fill(self.B.Zones())

    def save(self, path, uuids_path=None):
        self.B.Save(path)
        if uuids_path:
            json.dump({"added": self.added, "log": self.log}, open(uuids_path, "w"), indent=1)
