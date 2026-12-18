"""Replace D208 (MBR130T1G, USB 5 V into VIN_OR) with a TI LM73100 ideal diode.

Usage: python3 -I add_lm73100.py

Source: LM73100 datasheet SNOSDC0A (Datasheets/LM7310.pdf).
  - Table 5-1 pin functions, 6.1 abs max, 6.3 recommended, 6.5 electrical characteristics
  - RPW0010A package outline / land pattern / stencil (pages 49-51); pad geometry measured
    from the 30X drawings and checked against every dimension given there.
Does, once (each step refuses to run twice):
  1. library/footprints/cwradar.pretty/Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm.kicad_mod
  2. LM73100RPWR symbol in library/symbols/cwradar.kicad_sym (Citrus fields, DigiKey link)
  3. Frontend/power_input.kicad_sch: remove D208, place OR201 + R217/R218 EN divider + C206 COUT
  4. Frontend/regulators.kicad_sch: notes that cited the D208 drop
"""
import json
import re
import uuid

ROOT = "/home/eon/Formula/CWRadar"
LIB = f"{ROOT}/library/symbols/cwradar.kicad_sym"
FPDIR = f"{ROOT}/library/footprints/cwradar.pretty"
SHEET = f"{ROOT}/Frontend/power_input.kicad_sch"
REGS = f"{ROOT}/Frontend/regulators.kicad_sch"
PARTS = f"{ROOT}/.redraw-work/digikey_parts.json"
PATH = "/b0666bf5-aed6-40cf-96a3-97fbd780bef0/e5e52606-975f-563b-9bcb-7c3ef0131eff"  # Power_Input instance

MPN = "LM73100RPWR"
FP_NAME = "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm"
DS = "https://www.ti.com/lit/ds/symlink/lm73100.pdf"
DK = "https://www.digikey.com/en/products/detail/texas-instruments/LM73100RPWR/13627234"
DESC = "Ideal diode, integrated back-to-back FETs, 2.7-23 V, 5.5 A, 28.4 mOhm, reverse current blocking, VQFN-HR-10 2x2"


def U():
    return str(uuid.uuid4())


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ------------------------------------------------------------------ 1. footprint
def footprint():
    def rr(num, x, y, w, h, layers='"F.Cu" "F.Mask" "F.Paste"', ratio=None):
        ratio = ratio if ratio is not None else round(0.05 / min(w, h), 4)
        return (f'\t(pad "{num}" smd roundrect\n\t\t(at {fmt(x)} {fmt(y)})\n\t\t(size {fmt(w)} {fmt(h)})\n'
                f'\t\t(layers {layers})\n\t\t(roundrect_rratio {ratio})\n\t)')

    def corner(num, ax, ay, leg):
        """L pad: 0.6 x 0.3 anchor rect plus a 0.25 x 0.65 leg toward the package edge (pad-relative)."""
        x0, x1, y0, y1 = leg
        pts = f"(xy {fmt(x0)} {fmt(y0)}) (xy {fmt(x1)} {fmt(y0)}) (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x0)} {fmt(y1)})"
        return (f'\t(pad "{num}" smd custom\n\t\t(at {fmt(ax)} {fmt(ay)})\n\t\t(size 0.3 0.3)\n'
                f'\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t(options\n\t\t\t(clearance outline)\n\t\t\t(anchor rect)\n\t\t)\n'
                f'\t\t(primitives\n\t\t\t(gr_rect\n\t\t\t\t(start -0.3 -0.15)\n\t\t\t\t(end 0.3 0.15)\n\t\t\t\t(width 0)\n\t\t\t\t(fill yes)\n\t\t\t)\n'
                f'\t\t\t(gr_poly\n\t\t\t\t(pts\n\t\t\t\t\t{pts}\n\t\t\t\t)\n\t\t\t\t(width 0)\n\t\t\t\t(fill yes)\n\t\t\t)\n\t\t)\n\t)')

    def line(x0, y0, x1, y1, layer, w):
        return (f'\t(fp_line\n\t\t(start {fmt(x0)} {fmt(y0)})\n\t\t(end {fmt(x1)} {fmt(y1)})\n'
                f'\t\t(stroke\n\t\t\t(width {w})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t)')

    def text(kind, val, y, layer, hide=False):
        h = "\n\t\t(hide yes)" if hide else ""
        return (f'\t(property "{kind}" "{val}"\n\t\t(at 0 {fmt(y)} 0)\n\t\t(layer "{layer}"){h}\n'
                f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {"0.5 0.5" if kind == "Ref" else "1 1"})\n\t\t\t\t(thickness {"0.08" if kind == "Ref" else "0.15"})\n\t\t\t)\n\t\t)\n\t)')

    pads = [
        # left column 1-4 (top to bottom), right column 7-10 (bottom to top), bars 5 (IN) and 6 (OUT)
        corner(1, -0.9, -0.7, (0.05, 0.3, -0.5, 0.15)),
        rr(2, -0.9, -0.225, 0.6, 0.25),
        rr(3, -0.9, 0.225, 0.6, 0.25),
        corner(4, -0.9, 0.7, (0.05, 0.3, -0.15, 0.5)),
        rr(5, -0.25, 0, 0.3, 2.4, '"F.Cu" "F.Mask"', 0.1667),
        rr(6, 0.25, 0, 0.3, 2.4, '"F.Cu" "F.Mask"', 0.1667),
        corner(7, 0.9, 0.7, (-0.3, -0.05, -0.15, 0.5)),
        rr(8, 0.9, 0.225, 0.6, 0.25),
        rr(9, 0.9, -0.225, 0.6, 0.25),
        corner(10, 0.9, -0.7, (-0.3, -0.05, -0.5, 0.15)),
    ]
    # stencil (page 51): bars split in two 0.284 x 1.063 apertures each (82 %)
    for x in (-0.25, 0.25):
        for y in (-0.6275, 0.6275):
            pads.append(rr("", x, y, 0.284, 1.063, '"F.Paste"', 0.1761))

    gfx = []
    c = 1.45  # courtyard: pad extent 1.2 + 0.25
    gfx += [line(-c, -c, c, -c, "F.CrtYd", 0.05), line(c, -c, c, c, "F.CrtYd", 0.05),
            line(c, c, -c, c, "F.CrtYd", 0.05), line(-c, c, -c, -c, "F.CrtYd", 0.05)]
    b = 1.0  # fab body, pin 1 chamfer
    gfx += [line(-b + 0.3, -b, b, -b, "F.Fab", 0.1), line(b, -b, b, b, "F.Fab", 0.1),
            line(b, b, -b, b, "F.Fab", 0.1), line(-b, b, -b, -b + 0.3, "F.Fab", 0.1),
            line(-b, -b + 0.3, -b + 0.3, -b, "F.Fab", 0.1)]
    s = 1.33  # silk: pin-1 corner tick outside the pin-1 pad
    gfx += [line(-s, -s, -1.0, -s, "F.SilkS", 0.12), line(-s, -s, -s, -1.0, "F.SilkS", 0.12)]

    out = "\n".join([
        f'(footprint "{FP_NAME}"',
        "\t(version 20260206)",
        '\t(generator "pcbnew")',
        '\t(layer "F.Cu")',
        '\t(descr "TI RPW0010A VQFN-HR 10 pin 2x2 mm, 0.45 mm pitch, HotRod (LM73100, SNOSDC0A pp. 49-51)")',
        '\t(tags "VQFN-HR HotRod RPW0010A LM73100")',
        text("Reference", "REF**", -2.3, "F.SilkS"),
        text("Value", FP_NAME, 2.3, "F.Fab"),
        '\t(attr smd)',
        '\t(duplicate_pad_numbers_are_jumpers no)',
        *gfx,
        '\t(fp_text user "${REFERENCE}"\n\t\t(at 0 0 0)\n\t\t(layer "F.Fab")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 0.5 0.5)\n\t\t\t\t(thickness 0.08)\n\t\t\t)\n\t\t)\n\t)',
        *pads,
        '\t(embedded_fonts no)',
        # closest stock body: TI RUN0010A 2x2 10-pin WQFN (pads differ, body outline matches)
        '\t(model "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/Texas_RUN0010A_WQFN-10_2x2mm_P0.5mm.step"\n'
        '\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)',
        ")",
    ])
    return out + "\n"


# ------------------------------------------------------------------ 2. symbol
PINS = [  # (number, name, type, x, y, rot) in symbol units (Y up)
    ("5", "IN", "power_in", -10.16, 5.08, 0),
    ("1", "EN/UVLO", "input", -10.16, -2.54, 0),
    ("2", "OVLO", "input", -10.16, -5.08, 0),
    ("4", "PGTH", "input", -10.16, -7.62, 0),
    ("6", "OUT", "power_out", 10.16, 5.08, 180),
    ("3", "PG", "open_collector", 10.16, -2.54, 180),
    ("9", "IMON", "passive", 10.16, -5.08, 180),
    ("7", "DVDT", "passive", 10.16, -7.62, 180),
    ("10", "DNC", "no_connect", 10.16, -10.16, 180),
    ("8", "GND", "power_in", 0, -15.24, 90),
]


def symbol(name, ind):
    t = "\t" * ind
    font = f"{t}\t\t\t(effects\n{t}\t\t\t\t(font\n{t}\t\t\t\t\t(size 1.27 1.27)\n{t}\t\t\t\t)\n{t}\t\t\t)"

    def prop(k, v, at="0 0 0", hide=True):
        h = f"\n{t}\t\t(hide yes)" if hide else ""
        return (f'{t}\t(property "{k}" "{v}"\n{t}\t\t(at {at})\n{t}\t\t(show_name no)\n{t}\t\t(do_not_autoplace no){h}\n'
                f'{t}\t\t(effects\n{t}\t\t\t(font\n{t}\t\t\t\t(size 1.27 1.27)\n{t}\t\t\t)\n{t}\t\t)\n{t}\t)')

    pins = []
    for num, pname, ptype, x, y, rot in PINS:
        pins.append(f'{t}\t\t(pin {ptype} line\n{t}\t\t\t(at {fmt(x)} {fmt(y)} {rot})\n{t}\t\t\t(length 2.54)\n'
                    f'{t}\t\t\t(name "{pname}"\n{font.replace(t + chr(9) * 3, t + chr(9) * 4)}\n{t}\t\t\t)\n'
                    f'{t}\t\t\t(number "{num}"\n{font.replace(t + chr(9) * 3, t + chr(9) * 4)}\n{t}\t\t\t)\n{t}\t\t)')
    base = name.split(":")[-1]
    return "\n".join([
        f'{t}(symbol "{name}"',
        f"{t}\t(exclude_from_sim no)", f"{t}\t(in_bom yes)", f"{t}\t(on_board yes)", f"{t}\t(in_pos_files yes)",
        f"{t}\t(duplicate_pin_numbers_are_jumpers no)",
        prop("Reference", "OR", "0 10.16 0", False),
        prop("Value", "LM73100", "0 -17.78 0", False),
        prop("Footprint", f"cwradar:{FP_NAME}"),
        prop("Datasheet", DS),
        prop("Description", DESC),
        prop("Manufacturer", "Texas Instruments"),
        prop("Mfg Part #", MPN),
        prop("Distributor Link 1", DK),
        prop("Distributor Link 2", ""),
        prop("LCSC", ""),
        f'{t}\t(symbol "{base}_0_1"\n{t}\t\t(rectangle\n{t}\t\t\t(start -7.62 7.62)\n{t}\t\t\t(end 7.62 -12.7)\n'
        f'{t}\t\t\t(stroke\n{t}\t\t\t\t(width 0.254)\n{t}\t\t\t\t(type default)\n{t}\t\t\t)\n'
        f'{t}\t\t\t(fill\n{t}\t\t\t\t(type background)\n{t}\t\t\t)\n{t}\t\t)\n{t}\t)',
        f'{t}\t(symbol "{base}_1_1"', *pins, f"{t}\t)",
        f"{t}\t(embedded_fonts no)",
        f"{t})",
    ])


# ------------------------------------------------------------------ 3. sheet helpers
def lib_block(sheet, lib_id):
    m = re.search(rf'\n\t\t\(symbol "{re.escape(lib_id)}"\n.*?\n\t\t\)(?=\n)', sheet, re.S)
    assert m, lib_id
    return m.group(0)


def lib_props(sheet, lib_id):
    blk = lib_block(sheet, lib_id)
    return re.findall(r'\n\t\t\t\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', blk)


def lib_pins(sheet, lib_id):
    return re.findall(r'\(number "([^"]+)"', lib_block(sheet, lib_id))


def place(sheet, lib_id, ref, x, y, ref_at, val_at, justify=None, power=False):
    props = lib_props(sheet, lib_id)
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    out = [f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {fmt(x)} {fmt(y)} 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n'
           f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
           f'\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "{U()}")']
    for k, v in props:
        if k.startswith("ki_"):
            continue
        if k == "Reference":
            v, at, show = ref, ref_at, not power
        elif k == "Value":
            at, show = val_at, True
        else:
            at, show = (x, y), False
        h = "" if show else "\n\t\t\t(hide yes)"
        jj = j if show and not power else ""
        out.append(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {fmt(at[0])} {fmt(at[1])} 0){h}\n\t\t\t(show_name no)\n'
                   f'\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){jj}\n\t\t\t)\n\t\t)')
    for p in lib_pins(sheet, lib_id):
        out.append(f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)')
    out.append(f'\t\t(instances\n\t\t\t(project "Frontend"\n\t\t\t\t(path "{PATH}"\n\t\t\t\t\t(reference "{ref}")\n'
               f'\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)')
    return "\n".join(out)


def wire(x1, y1, x2, y2):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})\n\t\t)\n'
            f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')


def junction(x, y):
    return f'\t(junction\n\t\t(at {fmt(x)} {fmt(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)'


def nc(x, y):
    return f'\t(no_connect\n\t\t(at {fmt(x)} {fmt(y)})\n\t\t(uuid "{U()}")\n\t)'


def label(name, x, y, size=1.27):
    return (f'\t(label "{name}"\n\t\t(at {fmt(x)} {fmt(y)} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n'
            f'\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')


def drop(sheet, pattern, what):
    new, n = re.subn(pattern, "", sheet, count=1, flags=re.S)
    assert n == 1, what
    return new


# ------------------------------------------------------------------ main
fp_path = f"{FPDIR}/{FP_NAME}.kicad_mod"
import os
assert not os.path.exists(fp_path), "footprint exists"
lib = open(LIB, encoding="utf-8").read()
assert f'\n\t(symbol "{MPN}"\n' not in lib, "symbol exists"
sh = open(SHEET, encoding="utf-8").read()
assert '"Reference" "D208"' in sh and "OR201" not in sh, "sheet already converted"
regs = open(REGS, encoding="utf-8").read()

# 1. footprint
open(fp_path, "w", encoding="utf-8").write(footprint())

# 2. library symbol: insert before the library's closing paren
k = lib.rstrip().rfind("\n)")
lib = lib[:k] + "\n" + symbol(MPN, 1) + lib[k:]
open(LIB, "w", encoding="utf-8").write(lib)
parts = json.load(open(PARTS, encoding="utf-8"))
parts[MPN] = {"manufacturer_dk": "Texas Instruments", "digikey": DK, "datasheet": DS,
              "digikey_pn": "296-LM73100RPWRCT-ND", "stock_2026_12_10": 42377}
open(PARTS, "w", encoding="utf-8").write(json.dumps(parts, indent=1))

# 3. sheet
# embed the symbol in lib_symbols (after the last embedded symbol)
m = re.search(r"\n\t\(lib_symbols\n(.*?)\n\t\)\n", sh, re.S)
sh = sh[:m.end(1)] + "\n" + symbol(f"cwradar:{MPN}", 2) + sh[m.end(1):]

# remove D208, its two wires and the old VIN_OR label
sh = drop(sh, r'\n\t\(symbol\n\t\t\(lib_id "cwradar:MBR130T1G"\)\n\t\t\(at 160\.02 40\.64 180\).*?\n\t\)(?=\n)', "D208")
sh = drop(sh, r'\n\t\(wire\n\t\t\(pts\n\t\t\t\(xy 156\.21 40\.64\) \(xy 152\.4 40\.64\)\n.*?\n\t\)(?=\n)', "wire in")
sh = drop(sh, r'\n\t\(wire\n\t\t\(pts\n\t\t\t\(xy 163\.83 40\.64\) \(xy 170\.18 40\.64\)\n.*?\n\t\)(?=\n)', "wire out")
sh = drop(sh, r'\n\t\(label "VIN_OR"\n\t\t\(at 170\.18 40\.64 0\).*?\n\t\)(?=\n)', "label")

# +VBUS power symbol moves down one row to the IC's IN pin (y 40.64 -> 45.72)
m = re.search(r'\n\t\(symbol\n\t\t\(lib_id "cwradar:\+VBUS"\)\n\t\t\(at 152\.4 40\.64 0\).*?\n\t\)(?=\n)', sh, re.S)
vb = re.sub(r"\(at 152\.4 ([\d.]+) ", lambda q: f"(at 152.4 {fmt(float(q.group(1)) + 5.08)} ", m.group(0))
sh = sh[:m.start()] + vb + sh[m.end():]

# block box and title grow to fit
assert sh.count("(start 144.78 22.86)\n\t\t(end 205.74 66.04)") == 1, "box"
sh = sh.replace("(start 144.78 22.86)\n\t\t(end 205.74 66.04)", "(start 144.78 22.86)\n\t\t(end 228.6 99.06)", 1)
old = '(text "USB 5V PATH"\n\t\t(exclude_from_sim no)\n\t\t(at 146.05 64.77 0)'
assert old in sh
sh = sh.replace(old, old.replace("(at 146.05 64.77 0)", "(at 146.05 97.79 0)"), 1)

# note
note_old = re.search(r'\(text "D208 MBR130T1G: USB 5 V into VIN_OR[^"]*"\n\t\t\(exclude_from_sim no\)\n\t\t\(at 147\.32 45\.72 0\)', sh)
assert note_old, "note"
note = ("OR201 LM73100 ideal diode (TI SNOSDC0A): USB 5 V into VIN_OR,\\n"
        "16 mV forward, 28 mOhm. Blocks the 9-12 V barrel back into VBUS\\n"
        "(OUT max VIN + 20 V). EN/UVLO 226k/100k: on 3.91 V, off 3.55 V.\\n"
        "OVLO, PGTH, IMON to GND (unused); PG, dVdt, DNC open. C206 1u COUT.\\n"
        "Only BUCK302 starts on USB (EN_BUCK2 3.79 V);\\n"
        "BUCK301 needs the 9-12 V barrel (EN_BUCK1 7.24 V).")
sh = sh.replace(note_old.group(0), f'(text "{note}"\n\t\t(exclude_from_sim no)\n\t\t(at 147.32 76.2 0)', 1)

# new parts (IC at 177.8, 50.8; pin ends: IN 167.64/45.72, EN 167.64/53.34, OVLO 55.88, PGTH 58.42,
# OUT 187.96/45.72, PG 53.34, IMON 55.88, DVDT 58.42, DNC 60.96, GND 177.8/66.04)
G = "power:GND"
items = [
    place(sh, f"cwradar:{MPN}", "OR201", 177.8, 50.8, (177.8, 39.37), (177.8, 41.91)),
    place(sh, "cwradar:226k", "R217", 160.02, 49.53, (157.48, 48.26), (157.48, 50.8), "right"),
    place(sh, "cwradar:100k", "R218", 160.02, 57.15, (157.48, 55.88), (157.48, 58.42), "right"),
    place(sh, "cwradar:1u_25V", "C206", 200.66, 49.53, (203.2, 48.26), (203.2, 50.8), "left"),
    place(sh, G, "#PWR252", 160.02, 60.96, (160.02, 67.31), (160.02, 64.77), power=True),
    place(sh, G, "#PWR253", 165.1, 60.96, (165.1, 67.31), (165.1, 64.77), power=True),
    place(sh, G, "#PWR254", 177.8, 66.04, (177.8, 72.39), (177.8, 69.85), power=True),
    place(sh, G, "#PWR255", 193.04, 63.5, (193.04, 69.85), (193.04, 67.31), power=True),
    place(sh, G, "#PWR256", 200.66, 53.34, (200.66, 59.69), (200.66, 57.15), power=True),
    wire(152.4, 45.72, 160.02, 45.72), wire(160.02, 45.72, 167.64, 45.72), junction(160.02, 45.72),
    wire(160.02, 53.34, 167.64, 53.34), junction(160.02, 53.34), label("USBOR_EN", 162.56, 53.34, 0.635),
    wire(167.64, 55.88, 165.1, 55.88), wire(167.64, 58.42, 165.1, 58.42),
    wire(165.1, 55.88, 165.1, 58.42), wire(165.1, 58.42, 165.1, 60.96), junction(165.1, 58.42),
    wire(187.96, 45.72, 200.66, 45.72), wire(200.66, 45.72, 210.82, 45.72), junction(200.66, 45.72),
    label("VIN_OR", 210.82, 45.72),
    wire(187.96, 55.88, 193.04, 55.88), wire(193.04, 55.88, 193.04, 63.5),
    nc(187.96, 53.34), nc(187.96, 58.42), nc(187.96, 60.96),
]
k = sh.rstrip().rfind("\n\t(sheet_instances")
if k < 0:
    k = sh.rstrip().rfind("\n)")
sh = sh[:k] + "\n" + "\n".join(items) + sh[k:]
open(SHEET, "w", encoding="utf-8").write(sh)

# 4. regulator notes that cited the D208 drop
for a, b in [("BUCK302 also runs from 5 V USB via D208 (+VIN ~4.4-4.9 V)",
              "BUCK302 also runs from 5 V USB via OR201 LM73100 (+VIN ~4.7-5.2 V)"),
             ("(USB 4.75 V - D208 0.35 V = 4.4 V min at +VIN).",
              "(USB 4.75 V through OR201 LM73100, ~4.7 V min at +VIN).")]:
    assert regs.count(a) == 1, a
    regs = regs.replace(a, b)
open(REGS, "w", encoding="utf-8").write(regs)
print("done")
