import os, sqlite3

db = os.path.join('backend', 'storage', 'predictions.db')
conn = sqlite3.connect(db)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
print('AI_PREDICTIONS pending', cur.execute("SELECT COUNT(*) FROM AI_PREDICTIONS WHERE status='PENDING'").fetchone()[0])
print('AI_PREDICTIONS win/loss', cur.execute("SELECT status, COUNT(*) FROM AI_PREDICTIONS WHERE status IN ('WIN','LOSS') GROUP BY status").fetchall())
print('PREDICTION_OUTCOMES rows', cur.execute("SELECT COUNT(*) FROM PREDICTION_OUTCOMES").fetchone()[0])
print('PREDICTION_LIFECYCLE states', cur.execute("SELECT current_state, COUNT(*) FROM PREDICTION_LIFECYCLE GROUP BY current_state").fetchall())
print('AI_LEARNING_DATASET rows', cur.execute("SELECT COUNT(*) FROM AI_LEARNING_DATASET").fetchone()[0])
print('AI_PATTERN_LIBRARY rows', cur.execute("SELECT COUNT(*) FROM AI_PATTERN_LIBRARY").fetchone()[0])
conn.close()
