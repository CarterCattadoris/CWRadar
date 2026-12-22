"""2026-12-21: (1) drop EN_ANALOG: LDO303/LDO306 EN to +VPRE like LDO304, remove R410 + its block, IO8 NC;
(2) ESD501 VBUS pin (5) NC instead of +3V3_D; (3) R513 10k -> 22k (Panasonic ERJ-2RKF2202X, YAGEO 22k out of stock)."""
import csv, io, re, uuid
R = "/home/eon/Formula/CWRadar"
U = lambda: str(uuid.uuid4())


def block_at(s, start_pat):
    """Return (a, b) span of the top-level item that contains start_pat (from its line start to its closing paren line)."""
    k = s.find(start_pat); assert k >= 0, start_pat
    a = s.rfind("\n\t(", 0, k + 1) + 1
    d = 0
    for j in range(a, len(s)):
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                return a, j + 2  # include newline
    raise ValueError


def drop(s, pat, check=None):
    a, b = block_at(s, pat)
    if check:
        assert check in s[a:b], (pat, check)
    return s[:a] + s[b:]


def sym_span(s, ref):
    k = s.find(f'(property "Reference" "{ref}"'); assert k > 0, ref
    a = s.rfind("\n\t(symbol\n", 0, k) + 1
    return block_at(s, s[a:a + 40])[0], block_at(s, s[a:a + 40])[1] if False else None


def drop_symbol(s, ref):
    k = s.find(f'(property "Reference" "{ref}"'); assert k > 0, ref
    a = s.rfind("\n\t(symbol\n", 0, k) + 1
    b = s.find("\n\t)\n", k) + 4
    return s[:a] + s[b:]


def nc(x, y):
    return f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{U()}")\n\t)\n'


def wire(x1, y1, x2, y2):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1} {y1}) (xy {x2} {y2})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
            f'\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def junction(x, y):
    return f'\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n'


def insert(s, items):
    k = s.rfind("\t(sheet_instances")
    k = k if k > 0 else s.rfind("\n)") + 1
    return s[:k] + items + s[k:]


# ---------------- library: 22k
LIB = f"{R}/library/symbols/cwradar.kicad_sym"
lib = open(LIB).read()
assert '\n\t(symbol "22k"\n' not in lib
i = lib.find('\n\t(symbol "10k"\n') + 1
j = lib.find('\n\t(symbol "', i + 5) + 1
b = lib[i:j].replace('(symbol "10k"', '(symbol "22k"').replace('(symbol "10k_', '(symbol "22k_')
for o, n in [('"Value" "10k"', '"Value" "22k"'),
             ('"Datasheet" "https://yageogroup.com/content/datasheet/asset/file/PYU-RC_GROUP_51_ROHS_L"',
              '"Datasheet" "https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf"'),
             ('"Description" "10. kOhm ±1% 0402 thick film"', '"Description" "22 kOhm ±1% 0402 thick film, AEC-Q200"'),
             ('"Manufacturer" "YAGEO"', '"Manufacturer" "Panasonic"'),
             ('"Mfg Part #" "RC0402FR-0710KL"', '"Mfg Part #" "ERJ-2RKF2202X"'),
             ('"Distributor Link 1" "https://www.digikey.com/en/products/detail/yageo/RC0402FR-0710KL/726523"',
              '"Distributor Link 1" "https://www.digikey.com/en/products/detail/panasonic-industry/ERJ-2RKF2202X/1746152"')]:
    assert b.count(o) == 1, o
    b = b.replace(o, n)
lib = lib[:j] + b + lib[j:]
open(LIB, "w").write(lib)
emb22 = "".join("\t" + ln + "\n" if ln else "\n" for ln in b.rstrip("\n").split("\n")).replace('(symbol "22k"', '(symbol "cwradar:22k"', 1)
F22 = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', b))

# ---------------- user_io: ESD501 pin 5 NC, R513 22k, note
f = f"{R}/Frontend/user_io.kicad_sch"; s = open(f).read()
s = drop_symbol(s, "#PWR516")
s = insert(s, nc(134.62, 66.04))
k = s.find('(property "Reference" "R513"'); a = s.rfind("\n\t(symbol\n", 0, k); e = s.find("\n\t)\n", k)
blk = s[a:e]
blk = blk.replace('(lib_id "cwradar:10k")', '(lib_id "cwradar:22k")')
for key in ["Value", "Datasheet", "Description", "Manufacturer", "Mfg Part #", "Distributor Link 1"]:
    blk, n = re.subn(rf'\(property "{re.escape(key)}" "[^"]*"', f'(property "{key}" "{F22[key]}"', blk, count=1)
    assert n == 1, key
s = s[:a] + blk + s[e:]
i = s.find("\t(lib_symbols\n"); end = s.find("\n\t)\n", i)
s = s[:end + 1] + emb22 + s[end + 1:]
old = "ESD501 on OUT only, rail +3V3_D. R512 1k,\\nR513 10k to +3V3_D: IO15 never sees 5 V."
new = ("ESD501 on OUT only, VBUS pin NC: a 5 V short\\nto J501 pin 1 stays below its 6 V Transil and\\n"
       "off +3V3_D; R512 1k limits it to ~1 mA.\\nR513 22k to +3V3_D: low <= 0.33 V at\\n0.2 V Vsat (ESP VIL 0.825 V).")
assert s.count(old) == 1; s = s.replace(old, new)
open(f, "w").write(s)

# ---------------- mcu: IO8 NC, remove R410 block
f = f"{R}/Frontend/mcu.kicad_sch"; s = open(f).read()
s = drop(s, '(hierarchical_label "EN_ANALOG"')
s = insert(s, nc(175.26, 129.54))
s = drop_symbol(s, "R410"); s = drop_symbol(s, "#PWR412")
s = drop(s, '(label "EN_ANALOG"')
s = drop(s, '(text "EN_ANALOG 100k pull-down')
s = drop(s, '(text "PULL-UPS / PULL-DOWNS"')
s = drop(s, "(start 254 81.28)", check="(end 335.28 129.54)")
o = "Spares (NC): GPIO1, 2, 5-7, 39, 41, 42."
assert s.count(o) == 1; s = s.replace(o, "Spares (NC): GPIO1, 2, 5-8, 39, 41, 42.")
if '(lib_id "cwradar:100k")' not in s:
    i = s.find('\n\t\t(symbol "cwradar:100k"\n'); j = s.find('\n\t\t(symbol "', i + 5)
    end = s.find("\n\t)\n", s.find("\t(lib_symbols\n"))
    j = j if 0 < j < end else end
    s = s[:i] + s[j:]
assert "EN_ANALOG" not in s
open(f, "w").write(s)

# ---------------- regulators: EN to IN (+VPRE) like LDO304
f = f"{R}/Frontend/regulators.kicad_sch"; s = open(f).read()
s = drop(s, '(hierarchical_label "EN_ANALOG"'); s = drop(s, '(hierarchical_label "EN_ANALOG"')
s = insert(s, wire(149.86, 48.26, 147.32, 48.26) + wire(147.32, 48.26, 147.32, 43.18) + junction(147.32, 43.18)
           + wire(149.86, 124.46, 147.32, 124.46) + wire(147.32, 124.46, 147.32, 119.38) + junction(147.32, 119.38))
o = "- LDO EN: LDO303 (+5V_RF) and LDO306 (+V_LNA) on EN_ANALOG (MCU, 100k pull-down); LDO304, LDO305 always on."
assert s.count(o) == 1
s = s.replace(o, "- LDO EN: all four TPS7A8300 EN pins tied to IN (+VPRE), always on. EN_ANALOG removed 2026-12-21.")
assert "EN_ANALOG" not in s.replace("EN_ANALOG removed", "")
open(f, "w").write(s)

# ---------------- root: sheet pins + wire
f = f"{R}/Frontend/Frontend.kicad_sch"; s = open(f).read()
for pat in ['\t\t(pin "EN_ANALOG" output\n', '\t\t(pin "EN_ANALOG" input\n']:
    assert s.count(pat) == 1, pat
    a = s.find(pat); b = s.find("\n\t\t)\n", a) + 5   # this pin block only (an rfind here once ate the
    assert s[a:b].count("(pin ") == 1                      # neighbouring pins: restored from backup)
    s = s[:a] + s[b:]
s = re.sub(r'\t\(wire\n\t\t\(pts\n\t\t\t\(xy 66\.04 106\.68\) \(xy 96\.52 106\.68\)\n\t\t\)\n(?:\t\t.*\n)*?\t\)\n', "", s, count=1)
assert "EN_ANALOG" not in s and "(xy 66.04 106.68) (xy 96.52 106.68)" not in s
open(f, "w").write(s)

# ---------------- BOM
f = f"{R}/Frontend/BOM_DigiKey.csv"
rows = list(csv.reader(io.StringIO(open(f, encoding="utf-8").read())))
for r in rows[1:]:
    refs = r[3].split(",")
    for gone in ("R410", "R513"):
        if gone in refs and r[1] in ("RC0402FR-07100KL", "RC0402FR-0710KL"):
            refs.remove(gone)
    r[3] = ",".join(refs); r[0] = str(len(refs))
rows.append(["1", "ERJ-2RKF2202X", "Panasonic Industry", "R513", "22k",
             "https://www.digikey.com/en/products/detail/panasonic-industry/ERJ-2RKF2202X/1746152"])
out = io.StringIO(); csv.writer(out, lineterminator="\n").writerows(rows); open(f, "w", encoding="utf-8").write(out.getvalue())
print("done")
