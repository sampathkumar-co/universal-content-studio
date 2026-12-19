"""Keep a dated, brand-specific evidence and experiment journal in SQLite."""
import argparse
from contextlib import closing
import datetime as dt
import json
from pathlib import Path
import sqlite3


FIELDS = {
    'creative_decision': ('brief_id', 'timestamp_seconds', 'change', 'reason', 'review_status'),
    'observation': ('metric', 'window', 'source'),
    'hypothesis': ('prediction', 'evidence'),
    'experiment_plan': ('variable', 'control', 'variant', 'metric', 'window', 'assignment'),
    'experiment_result': ('plan_id', 'sample_sizes', 'effect', 'uncertainty', 'decision', 'source'),
}


def add(db, brand, entry):
    kind = entry.get('kind')
    if not brand.strip() or kind not in FIELDS:
        raise ValueError('Brand and known entry kind are required')
    for name in FIELDS[kind]:
        if name not in entry or entry[name] is None or entry[name] == '':
            raise ValueError(f'Missing journal field {name}')
    payload = json.dumps(entry, ensure_ascii=True, allow_nan=False)
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS learning_log(
            id INTEGER PRIMARY KEY, brand TEXT, kind TEXT, logged_at TEXT, payload TEXT)""")
        if kind == 'experiment_result':
            plan_id = entry['plan_id']
            if type(plan_id) is not int or not connection.execute(
                "SELECT 1 FROM learning_log WHERE id=? AND brand=? AND kind='experiment_plan'",
                (plan_id, brand),
            ).fetchone():
                raise ValueError('Result must refer to an existing experiment plan for this brand')
        cursor = connection.execute(
            'INSERT INTO learning_log (brand, kind, logged_at, payload) VALUES (?, ?, ?, ?)',
            (brand, kind, now, payload))
        return dict(id=cursor.lastrowid, logged_at=now)


def list_entries(db, brand):
    with closing(sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        if not connection.execute(
            "SELECT 1 FROM sqlite_master WHERE name='learning_log'"
        ).fetchone():
            return []
        return [dict(id=id_, logged_at=logged_at, entry=json.loads(payload))
                for id_, logged_at, payload in connection.execute(
                    'SELECT id, logged_at, payload FROM learning_log WHERE brand=? ORDER BY id',
                    (brand,))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    parser.add_argument('brand')
    parser.add_argument('--add', type=Path, help='JSON entry to append')
    args = parser.parse_args()
    if args.add:
        result = add(args.database, args.brand, json.loads(args.add.read_text(encoding='utf-8-sig')))
    else:
        result = list_entries(args.database, args.brand)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
