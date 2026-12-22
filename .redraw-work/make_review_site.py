"""Build the local routing-review site (route-review/) for one stage.

Usage: python3 make_review_site.py <stage_id>
Stages are described in STAGES below (title, uuid file, blocks with boxes + notes + flags).
The site is plain HTML + SVG (no JS libs): an index of stages and one page per stage with a block-by-block
view, tables of every new item and the points Claude wants Carter to look at.
"""
import collections
import datetime
import html
import json
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import route_viz  # noqa: E402

ROOT = "/home/eon/Formula/CWRadar"
BOARD = f"{ROOT}/Frontend/Frontend.kicad_pcb"
SITE = f"{ROOT}/route-review"
mm = pcbnew.ToMM

STAGES = {
    "stage1": {
        "title": "Stage 1: power input and regulator blocks",
        "uuids": f"{ROOT}/.redraw-work/stage1_added.json",
        "summary": [
            "Power input: +VBUS into OR201 and its USBOR_EN divider. Your VIN_OR / BENCH_IN pours were kept as "
            "they were.",
            "+VIN: one F.Cu pour (priority 50) joins F201, C204, both bucks' input caps and pin 3s. A track goes "
            "to TP205 and the two EN divider tops.",
            "BUCK301 and BUCK302: tight input loops, small SW-node pours (priority 52), BST / SS / RT / FB on "
            "short tracks. The EN lines run out on B.Cu. Each FB divider top is sensed at the output caps through "
            "a B.Cu line.",
            "Output pours at each regulator: +VPRE over L301/C305/C306 and +3V3_D over L302/C311/C312. TP310 is "
            "tied in.",
            "Four TPS7A8300 blocks: local IN (+VPRE) and OUT pours (priority 51), GND pins tied to the EP, FB / "
            "NR / PG on short tracks, and output-side test points. The LDO306 output goes on to J301 for the "
            "HMC717A.",
            "GND vias at every cap return (2 at bulk caps), 0.6/0.3. No teardrops (yours).",
            "New DRC rule 'Fine-pitch power parts' (0.15 mm inside OR201 / USB201 / BUCK301 / BUCK302). It "
            "clears 25 of the 26 old pad-gap errors.",
            "Not in this stage: the runs between blocks (+VPRE buck to LDOs, +3V3_D to loads, +5V_A, "
            "+3V3_SYN, +VBUS to the light gate). Those are Stage 2.",
        ],
        "blocks": [
            {"id": "input", "name": "Power input (USB VBUS, OR201)", "box": (46, 84, 70, 99), "notes": [
                "+VBUS: 0.5 mm from C201 through R217 to OR201 pin 5. The last 0.7 mm is 0.3 mm wide, centred on "
                "the pad, to keep 0.2 mm from VIN_OR pin 6.",
                "USBOR_EN: R217 / R218 to OR201 pin 1. The rest of the input (VIN_OR, BENCH_IN, the GND vias) is "
                "yours and unchanged."]},
            {"id": "buck1", "name": "BUCK301 (+VPRE 5.63 V, 425 kHz)", "box": (63, 65, 83, 86), "notes": [
                "Input loop: pin 3 goes straight to C302 (100n) on a 0.3 mm track, plus the +VIN pour to C301. "
                "Pin 4 goes to C302.2 on a 0.3 mm GND track, with 2 vias at C301.2.",
                "SW node: one small pour joins pin 5, L301.1 and C304.2. BST loops round above C303.",
                "FB: R303/R304 sit at pin 8. The R303 top is sensed from the +VPRE pour by a 0.25 mm B.Cu line "
                "(about 11 mm).",
                "EN1 leaves between the pin columns and runs on B.Cu to TP301 and the EN_BUCK1 island."],
             "flags": [
                "C305 / C306 (output caps) return to GND about 10 mm from the IC GND pin. That's a placement "
                "consequence, handled with 2 vias per cap into L2.",
                "C301 (10u) sits about 2.8 mm from pin 3. C302 (100n) carries the fast edge right at the pins."]},
            {"id": "buck2", "name": "BUCK302 (+3V3_D, 1 MHz)", "box": (69, 82, 88, 97), "notes": [
                "The +VIN pour comes down beside C307 / C308 and necks to 0.35 mm into pin 3. That's set by the "
                "0.5 mm pitch with GND (pin 4) and EN (pin 2) on either side.",
                "Pin 4 goes to C308.2 on a 0.3 mm track, with GND vias at C308.2 and C307.2.",
                "SW pour joins pin 5, L302.1 and C310.2. BST, SS and FB are short tracks. The R306 top is sensed "
                "from the +3V3_D pour by a 0.25 mm B.Cu line routed under C309's via.",
                "EN2 runs up beside the VIN strip, then on B.Cu below your VIN_OR band to the D301 / R316 / R317 "
                "island."],
             "flags": [
                "The GND via at C307.2 (76.8, 84.25) sits close to your B.Cu VIN_OR band. The band refills around "
                "it and stays connected, but check you're happy with that."]},
            {"id": "en", "name": "EN dividers and +VIN taps (R308/R309, R316/R317, D301)",
             "box": (80, 72, 97, 88), "notes": [
                 "+VIN reaches TP205 (0.4 mm) and the 226k tops R308 / R316 (0.3 mm).",
                 "EN1 lands on TP301 and the EN_BUCK1 island. EN2 comes up through a via beside D301 pin 2 into "
                 "the EN_BUCK2 island."]},
            {"id": "ldo303", "name": "LDO303 (+5V_RF, demod)", "box": (18, 1, 30, 16), "notes": [
                "IN pour over C313 / C314 and pins 14-17. OUT pour over C317, R310 and C316 and pins 1/19/20.",
                "FB runs straight down the R310 / C316 / R311 column. PG goes to TP303 and NR to C315.",
                "+5V_RF leaves on 0.5 mm to R701 (the demod 0R) and on 0.3 mm to TP302."]},
            {"id": "ldo304", "name": "LDO304 (+5V_A, baseband)", "box": (21, 62, 34, 74), "notes": [
                "IN pour over C318 / C319. OUT pour over C322, C321 and R312. Pin 18 is tied to both the EP and "
                "C319.2.",
                "FB is one straight track across R312, C321 and R313. PG goes to TP305 and NR to C320."]},
            {"id": "ldo305", "name": "LDO305 (+3V3_SYN, synth)", "box": (45, 16.5, 58, 28), "notes": [
                "IN pour over C323 / C324. OUT pour over C327 / C326 and pins 1, 2 (SNS), 19 and 20.",
                "GND pins 8, 10 and 11 tie to the EP inside the package. Pin 6 ties to pin 8 just below the "
                "package, because pin 5 is too close for a direct stub."],
             "flags": ["+3V3_SYN to the PLL star (R601-R604 / R618 / R602) is Stage 2."]},
            {"id": "ldo306", "name": "LDO306 (+V_LNA, HMC717A)", "box": (83, 1, 99, 23), "notes": [
                "IN pour over C328 / C329. The OUT pour runs up the right side over C331, R314, C332 and R301.",
                "LNA_5V runs 0.5 mm from R301 through C334 / C333 to J301 pin 1. That covers about 100 mA for the "
                "HMC717A (Idd max), with margin."]},
        ],
    },
}


def items_by_uuid(B, uuids):
    out = {}
    for t in B.GetTracks():
        u = t.m_Uuid.AsString()
        if u in uuids:
            out[u] = t
    for z in B.Zones():
        u = z.m_Uuid.AsString()
        if u in uuids:
            out[u] = z
    return out


def item_xy(it, OX, OY):
    if isinstance(it, pcbnew.ZONE):
        b = it.GetBoundingBox()
        return mm(b.GetCenter().x) - OX, mm(b.GetCenter().y) - OY
    if it.GetClass() == "PCB_VIA":
        return mm(it.GetX()) - OX, mm(it.GetY()) - OY
    s, e = it.GetStart(), it.GetEnd()
    return (mm(s.x + e.x) / 2 - OX, mm(s.y + e.y) / 2 - OY)


def build(stage_id):
    st = STAGES[stage_id]
    B = pcbnew.LoadBoard(BOARD)
    OX, OY = route_viz.origin(B)
    uu = set(json.load(open(st["uuids"]))["added"])
    items = items_by_uuid(B, uu)
    os.makedirs(f"{SITE}/{stage_id}", exist_ok=True)

    # overview
    svg, _ = route_viz.render(B, (0, 0, 100, 100), highlight=uu, title="whole board: new copper bright, "
                              "existing dim", scale=9, show_refs=False, airwires=False)
    open(f"{SITE}/{stage_id}/overview.svg", "w").write(svg)

    blocks_html = []
    claimed = set()
    for blk in st["blocks"]:
        x0, y0, x1, y1 = blk["box"]
        svg, _ = route_viz.render(B, blk["box"], highlight=uu, title=blk["name"], scale=45)
        open(f"{SITE}/{stage_id}/{blk['id']}.svg", "w").write(svg)
        rows = collections.defaultdict(lambda: {"tracks": 0, "len": 0.0, "widths": set(), "vias": 0,
                                                "zones": 0, "layers": set()})
        for u, it in items.items():
            x, y = item_xy(it, OX, OY)
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            claimed.add(u)
            r = rows[it.GetNetname()]
            if isinstance(it, pcbnew.ZONE):
                r["zones"] += 1
                r["layers"].add("F" if it.IsOnLayer(pcbnew.F_Cu) else "B")
            elif it.GetClass() == "PCB_VIA":
                r["vias"] += 1
            else:
                r["tracks"] += 1
                r["len"] += mm(it.GetLength())
                r["widths"].add(f"{mm(it.GetWidth()):.2f}")
                r["layers"].add(it.GetLayerName()[0])
        trs = "".join(
            f"<tr><td>{html.escape(n)}</td><td>{'/'.join(sorted(r['layers']))}</td><td>{r['tracks']}</td>"
            f"<td>{r['len']:.1f}</td><td>{', '.join(sorted(r['widths']))}</td><td>{r['vias']}</td>"
            f"<td>{r['zones']}</td></tr>"
            for n, r in sorted(rows.items()))
        kx, ky = x0 + OX, y0 + OY
        notes = "".join(f"<li>{html.escape(n)}</li>" for n in blk.get("notes", []))
        flags = "".join(f"<li>{html.escape(n)}</li>" for n in blk.get("flags", []))
        blocks_html.append(f"""
<section id="{blk['id']}"><h2>{html.escape(blk['name'])}</h2>
<p class="where">Board-local box ({x0}, {y0}) to ({x1}, {y1}) mm. In KiCad (page coordinates) that starts at
X {kx:.1f}, Y {ky:.1f}. Hover any track, via or pad for its net.
<a href="{blk['id']}.svg" target="_blank">open the SVG full size</a></p>
<div class="view"><img src="{blk['id']}.svg" alt="{html.escape(blk['name'])}"></div>
<ul class="notes">{notes}</ul>
{'<div class="flags"><b>Please look at:</b><ul>' + flags + '</ul></div>' if flags else ''}
<table><tr><th>net</th><th>layer</th><th>track segs</th><th>length mm</th><th>widths mm</th><th>vias</th>
<th>new zones</th></tr>{trs}</table></section>""")
    unclaimed = len(items) - len(claimed)
    nets = collections.Counter(it.GetNetname() for it in items.values())
    n_tr = sum(1 for it in items.values() if not isinstance(it, pcbnew.ZONE) and it.GetClass() != "PCB_VIA")
    n_v = sum(1 for it in items.values() if not isinstance(it, pcbnew.ZONE) and it.GetClass() == "PCB_VIA")
    n_z = sum(1 for it in items.values() if isinstance(it, pcbnew.ZONE))
    toc = "".join(f'<li><a href="#{b["id"]}">{html.escape(b["name"])}</a></li>' for b in st["blocks"])
    summ = "".join(f"<li>{html.escape(s)}</li>" for s in st["summary"])
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(st['title'])}</title>
<link rel="stylesheet" href="../style.css"></head><body>
<p><a href="../index.html">all stages</a></p>
<h1>{html.escape(st['title'])}</h1>
<p class="meta">Generated {datetime.datetime.now():%Y-%m-%d %H:%M} from Frontend.kicad_pcb.
{len(items)} new items still on the board: {n_tr} track segments, {n_v} vias, {n_z} zones, on {len(nets)} nets.
{f'({unclaimed} items fall outside the block boxes.)' if unclaimed else ''}
In the views, <span class="f">F.Cu</span> and <span class="b">B.Cu</span> copper added in this stage is bright,
new vias are yellow and new zones are dashed. Existing copper is dim. Thin white lines are rough airwires between
pads (they ignore copper).</p>
<ul class="summary">{summ}</ul>
<h3>Blocks</h3><ol>{toc}</ol>
<section><h2>Whole board</h2><div class="view"><img src="overview.svg" alt="overview"></div></section>
{''.join(blocks_html)}
</body></html>"""
    open(f"{SITE}/{stage_id}/index.html", "w").write(page)

    css = """body{font-family:system-ui,sans-serif;max-width:1180px;margin:24px auto;padding:0 16px;color:#1d1d1d}
h1{font-size:1.6em}h2{margin-top:2.2em;border-bottom:1px solid #ccc;padding-bottom:4px}
.view{background:#0d1a12;border-radius:6px;padding:6px;overflow:auto}.view img{max-width:100%;height:auto;display:block}
table{border-collapse:collapse;margin-top:10px;font-size:.9em}td,th{border:1px solid #ccc;padding:3px 8px;text-align:left}
th{background:#f2f2f2}.flags{background:#fff6e0;border-left:4px solid #e0a000;padding:6px 12px;margin:10px 0}
.where,.meta{color:#555;font-size:.9em}.f{color:#d02020;font-weight:600}.b{color:#1e70d0;font-weight:600}
li{margin:3px 0}"""
    open(f"{SITE}/style.css", "w").write(css)
    stages = sorted(d for d in os.listdir(SITE) if os.path.isdir(f"{SITE}/{d}"))
    links = "".join(f'<li><a href="{d}/index.html">{html.escape(STAGES.get(d, {}).get("title", d))}</a></li>'
                    for d in stages)
    open(f"{SITE}/index.html", "w").write(
        f'<!doctype html><html><head><meta charset="utf-8"><title>CWRadar routing review</title>'
        f'<link rel="stylesheet" href="style.css"></head><body><h1>CWRadar routing review</h1>'
        f'<p>One page per routing stage. Each page shows the copper Claude added, block by block.</p>'
        f'<ul>{links}</ul></body></html>')
    print("site:", SITE, "items", len(items), "unclaimed", unclaimed)


if __name__ == "__main__":
    build(sys.argv[1])
