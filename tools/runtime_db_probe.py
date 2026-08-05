import os
import sqlite3

db = os.path.join('backend', 'storage', 'predictions.db')
print('db_exists', os.path.exists(db))
conn = sqlite3.connect(db)
cur = conn.cursor()
print('tables', cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall())
print('AI_PREDICTIONS count', cur.execute('SELECT COUNT(*) FROM AI_PREDICTIONS').fetchone()[0])
print('AI_META_REPORT count', cur.execute('SELECT COUNT(*) FROM AI_META_REPORT').fetchone()[0])
conn.close()
