"""punah: hue summary.

Reads one color per line, reports the hue family of each and ends with a
summary of how many colors fall into each family.

>>> parse("#f00")
((1.0, 0.0, 0.0, 1.0), 'hex3')
>>> family(*parse("#0000ff")[0][:3])
(240, 'blue')
>>> family(0.5, 0.5, 0.5)
(0, 'neutral')
>>> check("#FF0000")
('repair', 'hue 0 (red), saturation 100%; hex should be lowercase #ff0000', '#ff0000')
>>> check("#808080")[1]
'neutral, no hue (gray)'
>>> check("hsl(60 100% 50%)")[0]
'note'
>>> check("blue")[0]
'pass'
>>> check("bogus")[0]
'note'
>>> run([])
2
"""
import colorsys
import json
import re
import sys
from collections import Counter

VERSION = "0.3.6"

NAMED = {"red": "#ff0000", "orange": "#ffa500", "yellow": "#ffff00", "green": "#008000", "blue": "#0000ff",
         "purple": "#800080", "gray": "#808080", "white": "#ffffff", "black": "#000000", "cyan": "#00ffff"}
X11 = {"green", "purple", "gray"}
FAMILIES = [(15, "red"), (45, "orange"), (70, "yellow"), (165, "green"), (200, "cyan"),
            (260, "blue"), (295, "purple"), (345, "magenta"), (361, "red")]


def parse(v):
    """Return ((r, g, b, alpha), form) with channels in 0-1, or None."""
    s = v.strip().lower()
    if s in NAMED:
        return parse(NAMED[s])[0], "name"
    m = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", s)
    if m:
        h = m.group(1)
        full = "".join(c * 2 for c in h) if len(h) < 6 else h
        n = [int(full[i:i + 2], 16) / 255 for i in range(0, len(full), 2)]
        return (n[0], n[1], n[2], n[3] if len(n) == 4 else 1.0), "hex%d" % len(h)
    m = re.fullmatch(r"(rgb|hsl)a?\(([^)]*)\)", s)
    if m:
        nums = [x for x in re.split(r"[\s,/]+", m.group(2).strip()) if x]
        try:
            vals = [float(x.rstrip("%").replace("deg", "")) for x in nums]
        except ValueError:
            return None
        if len(vals) < 3:
            return None
        alpha = vals[3] / (100 if nums[3].endswith("%") else 1) if len(vals) > 3 else 1.0
        if m.group(1) == "rgb":
            return (vals[0] / 255, vals[1] / 255, vals[2] / 255, alpha), "rgb" + ("%" if len(nums) > 3 and nums[3].endswith("%") else "")
        r, g, b = colorsys.hls_to_rgb(vals[0] / 360 % 1, vals[2] / 100, vals[1] / 100)
        return (r, g, b, alpha), "hsl" + ("%" if len(nums) > 3 and nums[3].endswith("%") else "")
    return None


def family(r, g, b):
    """Return (hue_degrees, family_name); neutral colors have no hue."""
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.05 or l < 0.02 or l > 0.98:
        return 0, "neutral"
    deg = round(h * 360)
    return deg, next(name for limit, name in FAMILIES if deg < limit)


def luminance(r, g, b):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def check(line):
    """Return (status, note, fixed_text) for one color."""
    v = line.strip()
    p = parse(v)
    if not p:
        return "note", "not a recognised color value", v
    (r, g, b, a), form = p
    deg, fam = family(r, g, b)
    s = colorsys.rgb_to_hls(r, g, b)[2]
    desc = "neutral, no hue (%s)" % ("gray" if 0.02 < luminance(r, g, b) < 0.98 else "black or white") if fam == "neutral" \
        else "hue %d (%s), saturation %d%%" % (deg, fam, round(s * 100))
    if form == "name":
        low = v.lower()
        extra = "; X11 spells %s differently from CSS" % low if low in X11 else ""
        return ("note" if extra else "pass"), "%s%s" % (desc, extra), v
    if form.startswith("hex"):
        h = v.lower()
        if form in ("hex3", "hex4") or v != h:
            full = "#" + "".join(c * 2 for c in h[1:]) if form in ("hex3", "hex4") else h
            why = "hex colors come in 3, 4, 6 and 8 digit forms; use %s" % full if form in ("hex3", "hex4") else "hex should be lowercase %s" % h
            return "repair", "%s; %s" % (desc, why), full
        return "pass", desc, v
    if form.endswith("%"):
        return "note", "%s; alpha written as a percentage, 0-1 is the more portable form" % desc, v
    if form.startswith("hsl"):
        return "note", "%s; HSL lightness is not perceptually uniform, relative luminance is %.2f" % (desc, luminance(r, g, b)), v
    return "pass", desc, v


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    fail_fast = stdin = write = nd = False
    files, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--fail-fast":
            fail_fast = True
        elif a == "--write":
            write = True
        elif a == "-":
            stdin = True
        elif a == "--format":
            i += 1
            if i >= len(argv) or argv[i] != "ndjson":
                print("punah: --format only supports ndjson", file=sys.stderr)
                return 2
            nd = True
        elif a.startswith("--"):
            print("punah: unknown option " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files and not stdin:
        print("usage: punah FILE", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if stdin else open(files[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        print("punah: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    rows = [l for l in text.splitlines() if l.strip() and not l.startswith(("# ", "//"))]
    found, out, fams = 0, [], Counter()
    for n, row in enumerate(rows, 1):
        status, note, fixed = check(row)
        out.append(fixed)
        p = parse(row)
        if p:
            fams[family(*p[0][:3])[1]] += 1
        found += status != "pass"
        print(json.dumps({"color": n, "status": status, "note": note}) if nd else "punah [%s] color #%d: %s" % (status, n, note))
        if fail_fast and status != "pass":
            break
    if fams and not nd:
        top = fams.most_common()
        print("punah [pass] hue summary: %s (dominant: %s)" % (", ".join("%s %d" % kv for kv in top), top[0][0]))
    elif nd:
        print(json.dumps({"summary": dict(fams.most_common())}))
    if write:
        data = "".join(o + "\n" for o in out)
        if stdin:
            sys.stdout.write(data)
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8") as f:
                f.write(data)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
