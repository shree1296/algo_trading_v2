import sqlite3, os, json
from datetime import datetime

db = os.path.join('backend', 'storage', 'predictions.db')
conn = sqlite3.connect(db)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
print('AI_PREDICTIONS recent rows:')
rows = cur.execute("SELECT id, status, prediction_type, scanner_name, regime, timestamp, win_probability, expected_rr FROM AI_PREDICTIONS ORDER BY timestamp DESC LIMIT 10").fetchall()
for row in rows:
    print(dict(row))
print('---status counts---')
counts = cur.execute("SELECT status, COUNT(*) FROM AI_PREDICTIONS GROUP BY status ORDER BY COUNT(*) DESC").fetchall()
for c in counts:
    print(c)
print('---latest outcome rows---')
outcomes = cur.execute("SELECT prediction_id, outcome, pnl_points, evaluated_at FROM PREDICTION_OUTCOMES ORDER BY evaluated_at DESC LIMIT 10").fetchall()
for row in outcomes:
    print(dict(row))
conn.close()
