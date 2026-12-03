"""Measure Khalil's new indexes on an independent, deterministic SQLite fixture."""
import argparse
import json
from pathlib import Path
import sqlite3
from statistics import median
from time import perf_counter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--records', type=int, default=50000)
    args = parser.parse_args()
    if args.records < 100:
        parser.error('Use at least 100 records')
    connection = sqlite3.connect(':memory:')
    connection.executescript('''CREATE TABLE asset_history(id INTEGER PRIMARY KEY,asset_id INTEGER,snapshot TEXT);
        CREATE TABLE incidents(id INTEGER PRIMARY KEY,asset_id INTEGER,assigned_analyst_id INTEGER);
        CREATE TABLE vulnerabilities(id INTEGER PRIMARY KEY,asset_id INTEGER);''')
    for table in ('asset_history', 'incidents', 'vulnerabilities'):
        extra = ", 'fixture'" if table == 'asset_history' else ', 2' if table == 'incidents' else ''
        connection.executemany(f'INSERT INTO {table} VALUES(?,?{extra})',
            ((i, i % 1000 + 1) for i in range(1, args.records+1)))
    queries = [
        ('assets history', 'SELECT * FROM asset_history WHERE asset_id=? ORDER BY id',
         'CREATE INDEX idx_asset_history_asset_id ON asset_history(asset_id,id)'),
        ('assets analyst permission', 'SELECT 1 FROM incidents WHERE asset_id=? AND assigned_analyst_id=2',
         'CREATE INDEX idx_incidents_asset_analyst ON incidents(asset_id,assigned_analyst_id)'),
        ('vulnerabilities by asset', 'SELECT id FROM vulnerabilities WHERE asset_id=? ORDER BY id',
         'CREATE INDEX idx_vulnerabilities_asset_id ON vulnerabilities(asset_id,id)')]
    results = []
    for label, query, index in queries:
        record = {'operation': label, 'query': query, 'parameter': 42}
        expected = None
        for phase in ('before', 'after'):
            # Compare the identical query and rows with only the index changed.
            if phase == 'after':
                connection.execute(index)
            rows = connection.execute(query, (42,)).fetchall()
            if expected is not None:
                assert rows == expected
            expected = rows
            trials = []
            for _ in range(15):
                start = perf_counter()
                for _ in range(20):
                    connection.execute(query, (42,)).fetchall()
                trials.append(perf_counter()-start)
            record[phase] = {'plan': [r[3] for r in connection.execute('EXPLAIN QUERY PLAN '+query, (42,))],
                'batch_20_median_seconds': median(trials), 'trials_seconds': trials, 'returned_rows': len(rows)}
        results.append(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'student': 'Khalil Ayoub', 'sqlite_version': sqlite3.sqlite_version,
        'records_per_table': args.records, 'scope': 'isolated in-memory SQL query batches; not HTTP or Docker latency',
        'measurements': results}, indent=2))
    print('Saved actual index measurements:', args.output)


if __name__ == '__main__':
    main()
