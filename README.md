# Python Assignment: Mystery Delivery System

This repository contains a dependency-free Python solution for the FastBox delivery simulator assignment.

## What It Does

- Reads delivery input from JSON.
- Assigns every package to the nearest agent using Euclidean distance.
- Simulates pickup from warehouse and delivery to destination.
- Produces `report.json` with:
  - packages delivered by each agent
  - total distance travelled
  - efficiency score
  - best agent

## Bonus Tasks Attempted

- Random delivery delays
- ASCII route visualization
- Dynamic agent joining mid-day
- Export top performer to CSV

## Run

Basic assignment output:

```bash
python3 delivery_simulator.py base_case.json
```

Run with all bonus features:

```bash
python3 delivery_simulator.py base_case.json --all-bonus
```

Run on any provided test case:

```bash
python3 delivery_simulator.py "Python Assignment(Delivery System Test Cases)/test_case_1.json" --all-bonus
```

## Output Files

With `--all-bonus`, the program creates:

- `report.json`
- `routes.txt`
- `top_performer.csv`

You can customize output paths:

```bash
python3 delivery_simulator.py base_case.json \
  --report outputs/report.json \
  --ascii-map outputs/routes.txt \
  --csv outputs/top_performer.csv \
  --random-delays \
  --dynamic-agent-after 2
```

## Tests

Run:

```bash
python3 -m unittest discover -s tests
```

The code supports both input formats present in the assignment folder:

- list-based format from `base_case.json`
- dictionary-based format from the test cases

