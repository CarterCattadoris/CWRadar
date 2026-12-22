"""Write cwradar:Sharp_LS013B7DH03_Panasonic_AYF531035 (panel lying flat, FPC straight into the connector).

Geometry, origin = glass centre, +y toward the FPC tail:
  Sharp LS013B7DH03 spec LD-26X06A Fig. 8-1: glass 26.6 x 30.3, A.A. 23.04 sq, A.A. centre 17.23 above the
  glass bottom edge, FPC 9.47 wide centred, tail 13.63 past the glass, terminals 1..10 right to left (display up).
  Panasonic Y5B (ACCTB1E 202309) p.4 section: FPC enters the front, insertion depth 1.50, terminals at the back
  (3.20); p.7 land pattern: signal 0.30 x 0.80 @ 0.5, holding 0.40 x 0.80, 1.00 c-c outboard of the end
  signals, 3.30 from signal outer edge to holding outer edge. Holding pads unnumbered (Panasonic: do not tie
  them to GND unless the end signals are GND too).
"""
OUT = "/home/eon/Formula/CWRadar/library/footprints/cwradar.pretty/Sharp_LS013B7DH03_Panasonic_AYF531035.kicad_mod"
GX, GY = 13.3, 15.15                 # glass half sizes
AA = 11.52; AAC = GY - 17.23         # active area half size, centre y
TAIL = GY + 13.63                    # FPC end
FRONT = TAIL - 1.50                  # connector front face = holding pad front edge
HOLD_Y = FRONT + 0.40
SIG_Y = FRONT + 3.30 - 0.40
BODY_X, BODY_BACK = 3.50, FRONT + 3.20


def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line\n\t\t(start {x1:.3f} {y1:.3f})\n\t\t(end {x2:.3f} {y2:.3f})\n'
            f'\t\t(stroke\n\t\t\t(width {w})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t)\n')


def rect(x1, y1, x2, y2, layer, w):
    return (line(x1, y1, x2, y1, layer, w) + line(x2, y1, x2, y2, layer, w)
            + line(x2, y2, x1, y2, layer, w) + line(x1, y2, x1, y1, layer, w))


def poly(pts, layer, w):
    return "".join(line(*pts[i], *pts[(i + 1) % len(pts)], layer, w) for i in range(len(pts)))


def text(kind, val, x, y, layer, size=1.0, hide=False):
    h = "\n\t\t(hide yes)" if hide else ""
    return (f'\t(property "{kind}" "{val}"\n\t\t(at {x:.3f} {y:.3f} 0)\n\t\t(layer "{layer}"){h}\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness {size * 0.15:.3f})\n\t\t\t)\n\t\t)\n\t)\n')


def fp_text(s, x, y, layer, size=0.8):
    return (f'\t(fp_text user "{s}"\n\t\t(at {x:.3f} {y:.3f} 0)\n\t\t(layer "{layer}")\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness {size * 0.15:.3f})\n\t\t\t)\n\t\t)\n\t)\n')


o = ['(footprint "Sharp_LS013B7DH03_Panasonic_AYF531035"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(layer "F.Cu")\n'
     '\t(descr "Sharp LS013B7DH03 1.28in memory LCD lying flat on the board, FPC straight into a Panasonic AYF531035 '
     '(Y5B 10 pin 0.5 mm). Glass outline from LD-26X06A Fig. 8-1, land pattern from Panasonic Y5B p.7")\n'
     '\t(tags "LCD memory Sharp LS013B7DH03 FPC 0.5mm AYF531035 Y5B")\n']
o.append(text("Reference", "REF**", 0, -GY - 1.2, "F.SilkS"))
o.append(text("Value", "LS013B7DH03_AYF531035", 0, BODY_BACK + 1.2, "F.Fab"))
o.append(text("Datasheet", "", 0, 0, "F.Fab", hide=True))
o.append(text("Description", "", 0, 0, "F.Fab", hide=True))
o.append('\t(attr smd)\n')
# fab: glass, active area, FPC tail, connector body
o.append(rect(-GX, -GY, GX, GY, "F.Fab", 0.1))
o.append(rect(-AA, AAC - AA, AA, AAC + AA, "F.Fab", 0.1))
o.append(poly([(-4.735, GY), (4.735, GY), (4.735, TAIL), (-4.735, TAIL)], "F.Fab", 0.1))
o.append(rect(-BODY_X, FRONT, BODY_X, BODY_BACK, "F.Fab", 0.1))
o.append(fp_text("${REFERENCE}", 0, AAC, "F.Fab", 1.0))
o.append(fp_text("no parts under glass or FPC", 0, AAC + 4, "F.Fab", 0.8))
# silk: glass corner marks + pin 1 arrow beside pad 1 (right end)
c = 2.0
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * (GX + 0.15), sy * (GY + 0.15)
        o.append(line(x, y, x - sx * c, y, "F.SilkS", 0.12))
        o.append(line(x, y, x, y - sy * c, "F.SilkS", 0.12))
o.append(poly([(3.0, SIG_Y + 0.9), (2.6, SIG_Y + 1.5), (3.4, SIG_Y + 1.5)], "F.SilkS", 0.12))
# courtyard: glass + tail/connector strip
m = 0.25
o.append(poly([(-GX - m, -GY - m), (GX + m, -GY - m), (GX + m, GY + m), (5.0, GY + m),
               (5.0, BODY_BACK + 0.5), (-5.0, BODY_BACK + 0.5),
               (-5.0, GY + m), (-GX - m, GY + m)], "F.CrtYd", 0.05))
for n in range(1, 11):
    x = 2.25 - (n - 1) * 0.5
    o.append(f'\t(pad "{n}" smd rect\n\t\t(at {x:.3f} {SIG_Y:.3f})\n\t\t(size 0.3 0.8)\n'
             f'\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t)\n')
for x in (-3.25, 3.25):
    o.append(f'\t(pad "" smd rect\n\t\t(at {x:.3f} {HOLD_Y:.3f})\n\t\t(size 0.4 0.8)\n'
             f'\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t)\n')
o.append(")\n")
open(OUT, "w").write("".join(o))
print("wrote", OUT, f"signal pads y={SIG_Y:.2f}, hold y={HOLD_Y:.2f}, overall {2*GX:.1f} x {BODY_BACK+GY:.2f} mm")
