import sqlite3
from archive.backend_legacy.storage.prediction_db import DB_PATH


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    rows = cur.fetchall()
    tables = [r[0] for r in rows]
    print('DB_PATH:', DB_PATH)
    print('tables_count:', len(tables))
    print('tables:')
    for t in tables:
        print(' -', t)

    # Also show whether layer14 expected tables exist
    expected = ['FEATURE_WEIGHTS', 'REGIME_WEIGHT_MATRIX', 'DRIFT_REPORT']
    print('expected_tables_present:', {t: (t in tables) for t in expected})

    conn.close()


if __name__ == '__main__':
    main()

