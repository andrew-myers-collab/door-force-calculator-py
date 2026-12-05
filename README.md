# door-force-calculator-py

[![ci](https://github.com/andrew-myers-collab/door-force-calculator-py/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/door-force-calculator-py/actions/workflows/ci.yml)

A door closer that is too strong, or a pressure difference across a door, can make a door too hard to open for a person in a wheelchair or for people who must leave in an emergency. This tool calculates the force at the handle of a hinged door from the door size, the closer torque, and the pressure difference, and compares it with public opening-force limits. It is a Python port of `door-force-calculator` (JavaScript) with the same rules and the same results on the same data. It is a planning aid, and a qualified person decides.

## Quick start

Python 3.12 or newer, standard library only.

```
python -m doorforce demo                 # report on samples/doors.csv
python -m doorforce demo FILE.csv        # report on your own schedule
python -m unittest discover -s tests -t .
```

CSV columns (header required, any order): `id,units,width,height,handle_offset,closer_moment,closer_force,dp,limit`.
`units` is `SI` (m, N m, N, Pa) or `US` (in, lbf in, lbf, in of water) per row. Give exactly one of `closer_moment` and `closer_force`.
A numeric `limit` is newtons (SI row) or lbf (US row).

Exit codes: 0 report printed (also when doors fail), 2 usage or input file error.

## Sample output

```
door-force-calculator: 9 doors from samples/doors.csv
DEMO-D01  PASS     17.9 N /  22.2 N  ADA2010-INT      margin   4.3 N
DEMO-D02  OVER     26.3 N /  22.2 N  ADA2010-INT      margin  -4.0 N  max dp 0.0 Pa  DFC004
DEMO-D03  PASS     20.9 N /  22.2 N  ADA2010-INT      margin   1.4 N  DFC002
DEMO-D04  OVER    135.4 N / 133.4 N  CODE-SET-MOTION  margin  -2.0 N  max dp 83.2 Pa
DEMO-D05  OVER    137.3 N / 133.4 N  CODE-SET-MOTION  margin  -3.8 N  max dp 83.6 Pa
DEMO-D06  NOCLOSE  -9.3 N / 133.4 N  CODE-SET-MOTION  DFC003 DFC005
DEMO-D07  CHECK    INP001 handle offset must be between 0 and half the width
DEMO-D08  CHECK    INP003 give exactly one closer value (moment or force), not negative
DEMO-D09  CHECK    INP004 unknown or missing limit: ADA2099
Summary: PASS 2, OVER 3, NOCLOSE 1, CHECK 3
Planning aid only. A qualified person must measure the door and decide.
```

## The formula

```
  hinge |<------------- W ------------->|
   ||===+==============================+==
   ||   |<-- a = W - d -->|<--- d --->|  latch edge
   ||                  handle
```

1. Moment arm of the handle: `a = W - d` (m). `d` is the distance from the handle to the latch edge.
2. Closer force at the handle: `Fc = M / a` for a moment `M`, or the entered force.
3. Pressure force at the handle (uniform pressure on the leaf, resultant at W/2): `Fp = W * A * dp / (2 * (W - d))`, `A = W * H`.
4. Total: `F = Fc + Fp`. Margin = limit - F. Ratio = F / limit.
5. Largest pressure difference: `maxDp = (limit - Fc) * 2 * (W - d) / (W * A)`; zero when the closer alone reaches the limit.

`dp` is positive when the pressure acts against the opening direction. Negative values are reported, not capped at zero.

## Limit presets

All values are newtons from lbf (1 lbf = 4.4482216152605 N).

- `ADA2010-INT` 22.2 N (5 lbf): 2010 ADA Standards for Accessible Design, 404.2.9. Interior hinged doors. Fire doors and exterior hinged doors are excluded.
- `CODE-SET-MOTION` 133.4 N (30 lbf): IBC 2024 1010.1.3 and NFPA 101 (2024), force to set an "other" swinging door in motion.
- `CODE-FULL-OPEN` 66.7 N (15 lbf): same sources, force to move the door to full open. The formula gives the force at the start of opening, so this preset adds note DFC006.
- `NFPA101-EXISTING` 222.4 N (50 lbf): NFPA 101 (2024), existing doors in existing buildings.
- A custom number.

The code values were confirmed from 2021-edition summaries only. ICC A117.1-2017 repeats the 5 lbf interior limit; a newer edition may exist. The user must check the edition that the local jurisdiction adopts. Unit constant: 1 in of water = 249.08891 Pa (at 4 C).

## Checks

| ID | Level | Trigger |
|---|---|---|
| DFC001 | error | F > limit (status OVER) |
| DFC002 | warning | 0.9 x limit <= F <= limit |
| DFC003 | warning | F <= 0, door may not close and latch (status NOCLOSE) |
| DFC004 | warning | limit <= Fc, no pressure margin |
| DFC005 | info | dp < 0, pressure assists opening |
| DFC006 | info | limit CODE-FULL-OPEN selected |
| INP001 | error | d <= 0 or d >= W/2 |
| INP002 | error | width, height or dp not a number, or width/height <= 0 |
| INP003 | error | both or neither closer value, or a negative one |
| INP004 | error | unknown or missing limit |
| INP005 | warning | width outside 0.6 to 1.5 m or height outside 1.8 to 3.0 m (still calculated) |

A row with an INP error gets status `CHECK` and no force values. A row with only INP005 is still calculated and keeps its PASS or OVER status.

## Design notes

- Package `doorforce`: `units`, `limits`, `force`, `csvio`, `check`, `report`. Doors and results are dataclasses.
- All math is in SI. US input converts once at the edge.
- The published door opening force equation in US units has a constant K of about 5.2. The code uses the SI form (K = 1). A test shows the K = 5.2 form agrees within 0.1 percent.
- The model gives the force at the start of opening only. The closer moment does not change with door angle.
- Latch release force is not added: the limits exclude it.
- The port must match the original, so `doorforce/jsnum.py` copies three JavaScript behaviors: number text parsing (`0x10`, `1e1`), one-decimal rounding that rounds ties away from zero, and number-to-text output.
- The golden files in `golden/` come from the original. Tests compare the port with them. A check against Node on 4000 random numbers found no difference in the rounding and number text.

## Differences from the original

- Left out: `index.html`, `view.js`, `session.js` (web page, state in `localStorage`). The browser page is not part of this port.
- Left out: the JavaScript tests of those files. The port has its own tests.
- The original has no JSON report and no CLI other than `demo.js`. The port has one command, `python -m doorforce demo [FILE]`, which replaces `node demo.js [FILE]`. Output text and exit codes are the same.
- The CSV result writer (`results_to_csv`) and the sentence function (`describe`) are in the library only, as in the original. No command prints them.
- The text of the error for a file that cannot be read comes from the operating system, so it differs from Node (exit code 2 is the same).
- All rules DFC001 to DFC006 and INP001 to INP005 are ported. No rule is left out.

## Limits

Static model. No closer curve, no hinge friction, no wind or stack effect (enter the pressure difference yourself). Hinged doors only. No sliding, folding, revolving or power doors. No fire-door rating decisions.

All data is synthetic.

This is a planning aid. It does not show that a door meets any code. A qualified person decides.

## License

MIT. See `LICENSE`.
