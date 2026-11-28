"""Check archived schedules against the distributed instances without CPLEX."""
import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'shared'))
from case_io import load
from validate import validate

cases = {p.stem.lower(): p for p in (ROOT / 'Cases').glob('*.xlsx')}
load_case = lru_cache(maxsize=None)(load)

def main():
    count = 0
    with (ROOT / 'evidence/run_index.csv').open() as stream:
        for row in csv.DictReader(stream):
            if row['validation'].lower() != 'true':
                continue
            folder = ROOT / 'archive' / row['run']
            settings = json.loads((folder / 'settings.json').read_text())['settings']
            flights, fleet, _ = load_case(cases[row['case'].lower()])
            route = folder / row['result_dir'].replace('\\', '/') / row['solution_file']
            value = validate(SimpleNamespace(**settings), flights, fleet,
                             json.loads(route.read_text()), int(row['capacity']))
            if abs(value - float(row['objective'])) > 1e-6:
                raise ValueError(f'Objective mismatch in {route}')
            count += 1
    print(f'Checked {count} archived schedules and objectives.')

if __name__ == '__main__':
    main()
