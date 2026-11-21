# Marks Entry Tool

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Enter student marks per subject; totals, percentage and grade per student, plus a class summary (average %, topper, lowest %).

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded. Students live in the browser until you save a summary (saved locally under `data/items.json`).

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules

- Percentage = total obtained / total maximum x 100 (per student, across that student's subjects).
- Grade scale is **user-editable** and shown on every result. Default: A>=90, B>=80, C>=70, D>=60, E>=50, F<50. This is a common school convention, **not a law** — change the thresholds to match your school/board.
- Class summary: class average % (mean of student percentages), topper (highest %), lowest %.
- Obtained marks can never exceed the subject maximum; every number comes from the marks you entered — nothing is invented.