# Golden files

The original `door-force-calculator` ran on each input file. Its outputs are saved here.
The original has no JSON report. The `results.json` files hold the result objects of its `checkDoor` function.

| Case | Input | What it covers |
|---|---|---|
| clean | `clean.input.csv` | Four doors that all pass, SI and US rows |
| defects | `defects.input.csv` | The sample file of the original: OVER, NOCLOSE, and input errors |
| edge | `edge.input.csv` | Limit equal to force, custom limit, bad units, text and hex numbers, quoted id, blank line, extra column, mixed case header |

For each case:

- `<case>.report.txt`: the text of `node demo.js <input>` from the original.
- `<case>.results.csv`: the output of `resultsToCsv` of the original.
- `<case>.results.json`: the result objects, with the key order of the original. Non-finite numbers are `null`.

The tests compare numbers for equality and text for equality. Report text uses one decimal.
