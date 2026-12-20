# punah

punah: point it at your color values, get a list of hue summary findings, nothing more.

punah - hue summary for color values, in Python


## Documentation

- [Usage guide](./USAGE.md): commands, flags and exit codes
- [Design notes](./DESIGN.md): scope and the decisions behind the output format
- [FAQ](./FAQ.md): common questions about hue summary
- [Changelog](./CHANGELOG.md): what changed in each release
- [Examples](./EXAMPLES.md): sample inputs and the reports they produce
- [Releases](https://github.com/gomyx/punah/releases) and [wiki](https://github.com/gomyx/punah/wiki)

## Motivation

It is easy to assume this is solved. It is not: hex colors come in 3, 4, 6 and 8 digit forms, while alpha may be written as 0-1 or as a percentage.

punah answers a simple question about a list of colors: which hues do they cover? Every color is placed into a hue family, and the run ends with a count per family so that a palette that is all blue, or a stylesheet that mixes six near-identical greens, is easy to see.

## Getting it

```sh
pip install git+https://github.com/gomyx/punah
```

Single file, standard library only. Works on Python 3.10 or newer. Without installing, run the file from a checkout:

```sh
python3 src/main.py palette.color
```

## Running it

```sh
python -m punah sample.color
```

The input has one color per line. A line that starts with `# ` (hash and a space) or `//` is a comment and blank lines are skipped. A bare `#` followed by hex digits is a color, not a comment. Accepted forms are hex (`#abc`, `#abcd`, `#aabbcc`, `#aabbccdd`), `rgb()` and `hsl()` with commas or spaces, and a small set of CSS names: red, orange, yellow, green, blue, purple, gray, white, black and cyan.

Here is a sample `palette.color`:

```
#FF0000
#0af
hsl(60 100% 50%)
green
rgb(30 144 255 / 50%)
#808080
#1e90ff
what
```

```sh
python3 src/main.py palette.color
```

```
punah [repair] color #1: hue 0 (red), saturation 100%; hex should be lowercase #ff0000
punah [repair] color #2: hue 200 (blue), saturation 100%; hex colors come in 3, 4, 6 and 8 digit forms; use #00aaff
punah [note] color #3: hue 60 (yellow), saturation 100%; HSL lightness is not perceptually uniform, relative luminance is 0.93
punah [note] color #4: hue 120 (green), saturation 100%; X11 spells green differently from CSS
punah [note] color #5: hue 210 (blue), saturation 100%; alpha written as a percentage, 0-1 is the more portable form
punah [pass] color #6: neutral, no hue (gray)
punah [pass] color #7: hue 210 (blue), saturation 100%
punah [note] color #8: not a recognised color value
punah [pass] hue summary: blue 3, red 1, yellow 1, green 1, neutral 1 (dominant: blue)
```

Exit codes: 0 clean, 1 findings, 2 unreadable input. The run above exits with 1, because some lines are `repair` or `note`. The final summary line is always labelled `pass` and does not count as a finding.

### Hue families

The hue is taken from the HSL model, in whole degrees, and mapped to a family:

| Degrees | Family |
|---|---|
| 345 to 360 and 0 to 14 | red |
| 15 to 44 | orange |
| 45 to 69 | yellow |
| 70 to 164 | green |
| 165 to 199 | cyan |
| 200 to 259 | blue |
| 260 to 294 | purple |
| 295 to 344 | magenta |

Colors with saturation below 5%, or lightness below 2% or above 98%, count as `neutral` and have no hue. Their line says `neutral, no hue` instead of a degree.

### Labels

| Label | Meaning |
|---|---|
| `pass` | nothing to report |
| `note` | a finding for a human to look at: an unknown value, a percentage alpha, an HSL input, or an X11 clash |
| `repair` | `--write` can rewrite it: upper-case hex, or a 3 or 4 digit hex form |

HSL values get a note because lightness in HSL is not perceptually uniform. The same 50% lightness is far brighter for yellow than for blue. The relative luminance printed in the note is the WCAG one, which is a better guide, and contrast ratios are built from it. The names `green`, `purple` and `gray` mean different colors in CSS and in X11, which is why they are noted.

### Neutrals and other forms

Black and white have no hue, and neither do grays. `rgb()` accepts commas, and `hsl()` accepts a `deg` suffix on the angle:

```sh
printf '#ffffff\n#000\nrgb(10, 200, 30)\nhsl(300deg, 80%%, 60%%)\n' | python3 src/main.py -
```

```
punah [pass] color #1: neutral, no hue (black or white)
punah [repair] color #2: neutral, no hue (black or white); hex colors come in 3, 4, 6 and 8 digit forms; use #000000
punah [pass] color #3: hue 126 (green), saturation 90%
punah [note] color #4: hue 300 (magenta), saturation 80%; HSL lightness is not perceptually uniform, relative luminance is 0.28
punah [pass] hue summary: neutral 2, green 1, magenta 1 (dominant: neutral)
```

When two families have the same count, the one seen first in the input is listed first. The dominant family in the summary is simply the first entry, and neutrals can be dominant.

## Flags

| Option | Effect |
|---|---|
| `-` | read from stdin |
| `--fail-fast` | stop at the first finding |
| `--write` | save a repaired copy as <input>.fixed |
| `--format ndjson` | one JSON object per color, then a summary object |

### Writing a repaired copy

```sh
python3 src/main.py --write palette.color
cat palette.color.fixed
```

```
#ff0000
#00aaff
hsl(60 100% 50%)
green
rgb(30 144 255 / 50%)
#808080
#1e90ff
what
```

Only the `repair` lines change, and everything else is copied as it was, one line per color. Comment and blank lines are dropped. The input is never modified. With `-` the corrected text goes to stdout after the report.

### JSON lines and stopping early

```sh
python3 src/main.py --format ndjson --fail-fast palette.color
```

```
{"color": 1, "status": "repair", "note": "hue 0 (red), saturation 100%; hex should be lowercase #ff0000"}
{"summary": {"red": 1}}
```

With `--format ndjson` the text summary line is replaced by an object with the family counts. `--fail-fast` stops after the first color that is not `pass`, and the summary covers only the colors seen so far.

## From code

```python
import sys
sys.path.insert(0, "src")
from main import run, check

code = run(["--format", "ndjson", "sample.color"])
raise SystemExit(code)
```

`check(line)` returns the status, the note and the rewritten text for one color, for example `check("#FF0000")`. `run(argv)` returns the exit code and never calls `sys.exit`. Pass each flag as its own list item, so `["--format", "ndjson"]` and not `["--format ndjson"]`.

## In pipelines

Check a color list from another command:

```sh
printf '#1e90ff\nblue\n' | python3 src/main.py -
```

```
punah [pass] color #1: hue 210 (blue), saturation 100%
punah [pass] color #2: hue 240 (blue), saturation 100%
punah [pass] hue summary: blue 2 (dominant: blue)
```

Exit status 0 here, so the command can gate a build. A color file in version control can be checked on every commit with `python3 src/main.py tokens.color || exit 1`.

## Known gaps

Malformed colors are flagged, not repaired. Wide-gamut spaces (`oklch()`, `color()`, `lab()`) are not read and show up as unrecognised. Only the ten color names listed above are known.

## Troubleshooting

**`usage: punah FILE`.** No input was named. Give a path or `-`.

**`cannot read`.** The path is missing, a directory, or not UTF-8.

**A hex line is ignored.** It should not be. Only lines beginning with `# ` or `//` are comments, so check for a space after the hash.

## Helping out

If it mis-reports something, attach the input; that is all I need.

## Notes on color values

Hex colors come in 3, 4, 6 and 8 digit forms. Alpha may be written as 0-1 or as a percentage. HSL lightness is not perceptually uniform; OKLCH is closer. WCAG contrast uses relative luminance, not perceived lightness. SRGB values are gamma-encoded, so averaging them darkens the result. Named CSS colors differ slightly from X11 names with the same spelling.

## Tests

The tests are doctests in `src/main.py`:

```sh
python3 -m doctest src/main.py
```

No output means every example passed.

## Choices made

Findings go to stdout, diagnostics to stderr. Flags only, no config file. Strict by default, with flags to loosen.

## History

- v0.1.0: initial tagged release.

## Scope

punah only handles hue summary for color values. Anything outside that, such as converting formats or fixing unrelated problems, is left to other tools so the output stays small and predictable.
