"""Add the onboard Sharp LS013B7DH03 memory LCD (2026-12-21).

- cwradar.kicad_sym: LCD_FPC_10P (J, Panasonic AYF531035, combined LCD+connector footprint)
  and LS013B7DH03 (DS, BOM-only, no pins, not on board).
- user_io.kicad_sch: DISPLAY SERIES block (R514-R517 33R) and DISPLAY block (J503, DS501,
  R518/R519 100k pull-downs, C505 100n DISP, C506/C507 1u VDDA/VDD).
- mcu.kicad_sch: hierarchical labels on IO35 SCLK, IO36 SI, IO37 CS, IO38 EXTCOMIN, IO40 DISP.
- Frontend.kicad_sch: sheet pins + wires MCU -> User_IO.
Run once; it refuses to run twice.
"""
import re
import uuid

ROOT = "/home/eon/Formula/CWRadar"
LIB = f"{ROOT}/library/symbols/cwradar.kicad_sym"
UIO = f"{ROOT}/Frontend/user_io.kicad_sch"
MCU = f"{ROOT}/Frontend/mcu.kicad_sch"
TOP = f"{ROOT}/Frontend/Frontend.kicad_sch"
PATH = "/b0666bf5-aed6-40cf-96a3-97fbd780bef0/5cfde6df-3bd2-515a-b1a3-775acf49fced"
U = lambda: str(uuid.uuid4())


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def prop(key, val, x, y, a, hide, size=1.27, indent=2):
    t = "\t" * indent
    h = f"{t}\t(hide yes)\n" if hide else ""
    return (f'{t}(property "{key}" "{val}"\n{t}\t(at {f(x)} {f(y)} {a})\n{h}{t}\t(show_name no)\n'
            f'{t}\t(do_not_autoplace no)\n{t}\t(effects\n{t}\t\t(font\n{t}\t\t\t(size {size} {size})\n'
            f'{t}\t\t)\n{t}\t)\n{t})\n')


# ------------------------------------------------------------------ library symbols
def pin(num, name, x, y, ang, typ="passive", length=3.81):
    return (f'\t\t\t(pin {typ} line\n\t\t\t\t(at {f(x)} {f(y)} {ang})\n\t\t\t\t(length {length})\n'
            f'\t\t\t\t(name "{name}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t\t(number "{num}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n'
            f'\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')


def lib_rect(x1, y1, x2, y2):
    return (f'\t\t\t(rectangle\n\t\t\t\t(start {f(x1)} {f(y1)})\n\t\t\t\t(end {f(x2)} {f(y2)})\n\t\t\t\t(stroke\n'
            f'\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type background)\n'
            f'\t\t\t\t)\n\t\t\t)\n')


def lib_symbol(name, ref, val, fields, ref_at, val_at, body, on_board=True, pin_names_hidden=False):
    pn = "\t\t(pin_names\n\t\t\t(offset 1.016)\n" + ("\t\t\t(hide yes)\n" if pin_names_hidden else "") + "\t\t)\n"
    ob = "yes" if on_board else "no"
    s = (f'\t(symbol "{name}"\n{pn}\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board {ob})\n'
         f'\t\t(in_pos_files {ob})\n\t\t(duplicate_pin_numbers_are_jumpers no)\n')
    s += prop("Reference", ref, *ref_at, 0, False, indent=2)
    s += prop("Value", val, *val_at, 0, False, indent=2)
    for k, v in fields:
        s += prop(k, v, 0, 0, 0, True, indent=2)
    s += f'\t\t(symbol "{name}_1_1"\n{body}\t\t)\n\t\t(embedded_fonts no)\n\t)\n'
    return s


FPC_FIELDS = [
    ("Footprint", "cwradar:Sharp_LS013B7DH03_Panasonic_AYF531035"),
    ("Datasheet", "https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/9053/Y5B-W.pdf"),
    ("Description", "Panasonic Y5B 10-pin 0.5 mm FPC connector (top+bottom contact) for the Sharp LS013B7DH03; "
                    "footprint includes the LCD glass outline"),
    ("Manufacturer", "Panasonic"), ("Mfg Part #", "AYF531035"),
    ("Distributor Link 1", "https://www.digikey.com/en/products/detail/panasonic-industry/AYF531035/2402937"),
    ("Distributor Link 2", ""), ("LCSC", ""),
]
LCD_FIELDS = [
    ("Footprint", ""),
    ("Datasheet", "https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/929/LS013B7DH03_Spec.pdf"),
    ("Description", "Sharp 1.28in 128x128 memory LCD, 3 V SPI, reflective (plugs into the FPC connector)"),
    ("Manufacturer", "Sharp Microelectronics"), ("Mfg Part #", "LS013B7DH03"),
    ("Distributor Link 1", "https://www.digikey.com/en/products/detail/sharp-microelectronics/LS013B7DH03/5300387"),
    ("Distributor Link 2", ""), ("LCSC", ""),
]
fpc_body = lib_rect(-5.08, 12.7, 5.08, -12.7)
for n, nm, y in [(1, "SCLK", 10.16), (2, "SI", 7.62), (3, "SCS", 5.08), (4, "EXTCOMIN", 2.54), (5, "DISP", 0)]:
    fpc_body += pin(n, nm, -8.89, y, 0)
for n, nm, y in [(6, "VDDA", 10.16), (7, "VDD", 7.62), (8, "EXTMODE", 5.08), (9, "VSS", -7.62), (10, "VSSA", -10.16)]:
    fpc_body += pin(n, nm, 8.89, y, 180)
lcd_body = lib_rect(-8.89, 3.81, 8.89, -3.81) + (
    '\t\t\t(text "1.28in 128x128\\nmemory LCD"\n\t\t\t\t(at 0 0 0)\n\t\t\t\t(effects\n\t\t\t\t\t(font\n'
    '\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')
NEW_LIB = {
    "LCD_FPC_10P": lib_symbol("LCD_FPC_10P", "J", "LCD_FPC_10P", FPC_FIELDS, (0, 13.97), (0, -13.97), fpc_body),
    "LS013B7DH03": lib_symbol("LS013B7DH03", "DS", "LS013B7DH03", LCD_FIELDS, (0, 5.08), (0, -5.08), lcd_body,
                              on_board=False),
}

lib = open(LIB).read()
assert '(symbol "LCD_FPC_10P"' not in lib, "already added"
lib = lib.rstrip()
assert lib.endswith(")")
lib = lib[:-1] + "".join(NEW_LIB.values()) + ")\n"
open(LIB, "w").write(lib)


def lib_block(name):
    i = lib.find(f'\n\t(symbol "{name}"\n')
    j = lib.find('\n\t(symbol "', i + 5)
    j = j if j > 0 else lib.rfind("\n)")
    return lib[i + 1:j + 1]


def embedded(name):
    b = lib_block(name).replace(f'(symbol "{name}"', f'(symbol "cwradar:{name}"', 1)
    return "".join("\t" + ln + "\n" if ln else "\n" for ln in b.rstrip("\n").split("\n"))


# ------------------------------------------------------------------ instances
def lib_props(name):
    b = lib_block(name)
    out = []
    for m in re.finditer(r'\n\t\t\(property "([^"]+)" "([^"]*)"\n\t\t\t\(at ([-\d.]+) ([-\d.]+) (\d+)\)\n((?:\t\t\t.*\n)*?)\t\t\)', b):
        k, v, x, y, a, rest = m.groups()
        if k.startswith("ki_"):
            continue
        out.append((k, v, float(x), float(y), int(a), "(hide yes)" in rest))
    pins = re.findall(r'\(number "([^"]+)"', b)
    return out, pins


def rot(x, y, r):
    if r == 0:
        return x, y
    if r == 90:
        return -y, x
    if r == 180:
        return -x, -y
    return y, -x


def inst(name, ref, x, y, r=0, value=None, board=True, lib_id=None, fields_at=None):
    props, pins = lib_props(name)
    ob = "yes" if board else "no"
    s = (f'\t(symbol\n\t\t(lib_id "{lib_id or "cwradar:" + name}")\n\t\t(at {f(x)} {f(y)} {r})\n\t\t(unit 1)\n'
         f'\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board {ob})\n'
         f'\t\t(in_pos_files {ob})\n\t\t(dnp no)\n\t\t(uuid "{U()}")\n')
    for k, v, px, py, a, hide in props:
        if k == "Reference":
            v = ref
        if k == "Value" and value:
            v = value
        dx, dy = rot(px, py, r)
        ang = (a + r) % 180
        if fields_at and k in fields_at:
            fx, fy, ang = fields_at[k]
            dx, dy = fx, -fy
        s += prop(k, v, x + dx, y - dy, ang, hide or (ref.startswith("#") and k == "Reference"))
    for p in pins:
        s += f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "Frontend"\n\t\t\t\t(path "{PATH}"\n\t\t\t\t\t(reference "{ref}")\n'
          f'\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return s


def wire(x1, y1, x2, y2):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
            f'\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def junction(x, y):
    return f'\t(junction\n\t\t(at {f(x)} {f(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n'


def label(name, x, y, r, size=1.27):
    j = "left bottom" if r == 0 else "right bottom"
    return (f'\t(label "{name}"\n\t\t(at {f(x)} {f(y)} {r})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def hlabel(name, shape, x, y, r):
    j = "left" if r == 0 else "right"
    return (f'\t(hierarchical_label "{name}"\n\t\t(shape {shape})\n\t\t(at {f(x)} {f(y)} {r})\n\t\t(effects\n'
            f'\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def text(s, x, y, title=False):
    if title:
        font = ('\t\t\t\t(face "Anton")\n\t\t\t\t(size 5.08 5.08)\n\t\t\t\t(thickness 0.254)\n\t\t\t\t(bold yes)\n'
                '\t\t\t\t(color 0 0 0 1)\n')
        j = "left bottom"
    else:
        font, j = "\t\t\t\t(size 1.27 1.27)\n", "left top"
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(effects\n\t\t\t(font\n{font}'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def box(x1, y1, x2, y2):
    return (f'\t(rectangle\n\t\t(start {f(x1)} {f(y1)})\n\t\t(end {f(x2)} {f(y2)})\n\t\t(stroke\n\t\t\t(width 0.254)\n'
            f'\t\t\t(type solid)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


pwr = [520]


def gnd(x, y):
    pwr[0] += 1
    return inst_power("GND", x, y)


def inst_power(kind, x, y):
    ref = f"#PWR{pwr[0]}"
    if kind == "GND":
        return (f'\t(symbol\n\t\t(lib_id "power:GND")\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n'
                f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n'
                f'\t\t(uuid "{U()}")\n'
                + prop("Reference", ref, x, y + 6.35, 0, True) + prop("Value", "GND", x, y + 3.81, 0, False)
                + prop("Footprint", "", x, y, 0, True) + prop("Datasheet", "", x, y, 0, True)
                + prop("Description", 'Power symbol creates a global label with name \\"GND\\" , ground', x, y, 0, True)
                + f'\t\t(pin "1"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
                + f'\t\t(instances\n\t\t\t(project "Frontend"\n\t\t\t\t(path "{PATH}"\n\t\t\t\t\t(reference "{ref}")\n'
                  f'\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return inst("+3V3_D", ref, x, y)


uio = open(UIO).read()
assert '"J503"' not in uio and '"DISP_SCLK"' not in uio
o = []
# ---------------- DISPLAY SERIES block
AX1, AX2, Y1, Y2 = 182.88, 233.68, 30.48, 96.52
o.append(box(AX1, Y1, AX2, Y2))
o.append(text("DISPLAY SERIES", AX1 + 1.27, Y2 - 1.27, title=True))
o.append(text("R514-R517 go at the ESP32 (IO35-IO38).\\n33R damps ringing on the ~70 mm run;\\n"
              "set these pins to GPIO_DRIVE_CAP_0 in\\nfirmware. Edges stay far under the 50 ns\\nmax (LD-26X06A Table 6-3-2).", AX1 + 2.54, 33.02))
for i, (sig, lab) in enumerate([("DISP_SCLK", "LCD_SCLK"), ("DISP_SI", "LCD_SI"), ("DISP_CS", "LCD_CS"),
                                ("DISP_EXTCOMIN", "LCD_EXTCOMIN")]):
    y = 50.8 + 7.62 * i
    o.append(hlabel(sig, "input", 203.2, y, 180))
    o.append(wire(203.2, y, 207.01, y))
    o.append(inst("33", f"R{514 + i}", 210.82, y, 90,
                  fields_at={"Reference": (0, -2.54, 90), "Value": (0, 2.54, 90)}))
    o.append(wire(214.63, y, 217.17, y))
    o.append(label(lab, 217.17, y, 0))
# ---------------- DISPLAY block
BX1, BX2 = 238.76, 330.2
o.append(box(BX1, Y1, BX2, Y2))
o.append(text("DISPLAY", BX1 + 1.27, Y2 - 1.27, title=True))
o.append(text("DS501 Sharp LS013B7DH03 1.28in 128x128 memory LCD, flat on the board, FPC into J503.\\n"
              "VDD/VDDA 2.7-3.3 V (Table 6-1, abs max 3.6 V): straight off +3V3_D, no LDO.\\n"
              "EXTMODE high: COM inversion on EXTCOMIN, 54-65 Hz from an LEDC channel.\\n"
              "C505-C507 per Fig. 9-1. R518/R519 hold SCS and DISP low through reset (Fig. 6-1).\\n"
              "J503 hold pads stay unconnected (Panasonic Y5B). ~12 uW static (Table 6-4).", BX1 + 2.54, 33.02))
JX, JY = 294.64, 66.04
LP, RP = JX - 8.89, JX + 8.89
yy = lambda local: JY - local
o.append(inst("LCD_FPC_10P", "J503", JX, JY, 0))
for lab, n_local in [("LCD_SCLK", 10.16), ("LCD_SI", 7.62), ("LCD_EXTCOMIN", 2.54)]:
    o.append(wire(LP - 7.62, yy(n_local), LP, yy(n_local)))
    o.append(label(lab, LP - 7.62, yy(n_local), 180))
# SCS with pull-down
ys = yy(5.08)
o.append(label("LCD_CS", 251.46, ys, 180))
o.append(wire(251.46, ys, LP, ys))
o.append(inst("100k", "R518", 254, ys + 3.81, 0))
o.append(junction(254, ys))
o.append(gnd(254, ys + 7.62))
# DISP with pull-down and C1
yd = yy(0)
o.append(hlabel("DISP_EN", "input", 269.24, yd, 180))
o.append(wire(269.24, yd, LP, yd))
o.append(inst("100k", "R519", 271.78, yd + 3.81, 0))
o.append(junction(271.78, yd))
o.append(gnd(271.78, yd + 7.62))
o.append(inst("100n", "C505", 276.86, yd + 3.81, 0))
o.append(junction(276.86, yd))
o.append(gnd(276.86, yd + 7.62))
# supply side
BUS = RP + 5.08
for loc in (10.16, 7.62, 5.08):
    o.append(wire(RP, yy(loc), BUS, yy(loc)))
top = yy(10.16) - 5.08
o.append(wire(BUS, top, BUS, yy(5.08)))
pwr[0] += 1
o.append(inst_power("+3V3_D", BUS, top))
o.append(junction(BUS, top))
o.append(junction(BUS, yy(10.16)))
o.append(junction(BUS, yy(7.62)))
o.append(wire(BUS, top, BUS + 13.97, top))
for k, cx in enumerate((BUS + 6.35, BUS + 13.97)):
    o.append(inst("1u", f"C{506 + k}", cx, top + 3.81, 0))
    o.append(gnd(cx, top + 7.62))
o.append(junction(BUS + 6.35, top))
# grounds
G = RP + 2.54
o.append(wire(RP, yy(-7.62), G, yy(-7.62)))
o.append(wire(RP, yy(-10.16), G, yy(-10.16)))
o.append(wire(G, yy(-7.62), G, yy(-10.16) + 2.54))
o.append(junction(G, yy(-10.16)))
o.append(gnd(G, yy(-10.16) + 2.54))
# BOM-only panel
o.append(inst("LS013B7DH03", "DS501", JX, 88.9, 0, board=False))

# embed lib symbols
emb = "".join(embedded(n) for n in ("33", "100k", "1u", "LCD_FPC_10P", "LS013B7DH03")
              if f'(symbol "cwradar:{n}"' not in uio)
i = uio.find("\t(lib_symbols\n")
end = uio.find("\n\t)\n", i)
uio = uio[:end + 1] + emb + uio[end + 1:]
# insert items before sheet_instances / end
k = uio.rfind("\t(sheet_instances")
k = k if k > 0 else uio.rfind("\n)") + 1
uio = uio[:k] + "".join(o) + uio[k:]
open(UIO, "w").write(uio)

# ------------------------------------------------------------------ MCU sheet labels
mcu = open(MCU).read()
R = 205.74
for name, y in [("DISP_SCLK", 121.92), ("DISP_SI", 124.46), ("DISP_CS", 127.0), ("DISP_EXTCOMIN", 129.54),
                ("DISP_EN", 134.62)]:
    nc = re.compile(r'\t\(no_connect\n\t\t\(at %s %s\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n' % (f(R), re.escape(f(y))))
    assert len(nc.findall(mcu)) == 1, (name, y)
    mcu = nc.sub(hlabel(name, "output", R, y, 0), mcu)
mcu = mcu.replace("Spares (NC): GPIO1, 2, 5-7, 35-42 (N16R2 is quad PSRAM, so 35-37 are free).",
                  "Display: IO35 SCLK, IO36 SI, IO37 CS, IO38 EXTCOMIN, IO40 DISP (IO39 skipped: pad-JTAG\\n"
                  "pull-up after reset). N16R2 is quad PSRAM, so 35-37 are usable. Spares (NC): GPIO1, 2, 5-7, 39, 41, 42.")
assert "Display: IO35 SCLK" in mcu
open(MCU, "w").write(mcu)

# ------------------------------------------------------------------ root sheet pins + wires
top_s = open(TOP).read()


def sheet_pin(name, io, x, y, r):
    j = "left" if r == 180 else "right"
    return (f'\t\t(pin "{name}" {io}\n\t\t\t(at {f(x)} {f(y)} {r})\n\t\t\t(uuid "{U()}")\n\t\t\t(effects\n'
            f'\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(justify {j})\n\t\t\t)\n\t\t)\n')


def add_pins(s, sheetname, pins):
    i = s.find(f'(property "Sheetname" "{sheetname}"')
    a = s.rfind("\n\t(sheet\n", 0, i)
    k = s.find("\n\t\t(instances", a)
    return s[:k + 1] + "".join(pins) + s[k + 1:]


rows = [("DISP_SCLK", 93.98), ("DISP_SI", 96.52), ("DISP_CS", 99.06), ("DISP_EXTCOMIN", 101.6), ("DISP_EN", 104.14)]
top_s = add_pins(top_s, "MCU", [sheet_pin(n, "output", 137.16, y, 0) for n, y in rows])
top_s = add_pins(top_s, "User_IO", [sheet_pin(n, "input", 167.64, y, 180) for n, y in rows])
k = top_s.rfind("\t(sheet_instances")
top_s = top_s[:k] + "".join(wire(137.16, y, 167.64, y) for _, y in rows) + top_s[k:]
open(TOP, "w").write(top_s)
print("done")
