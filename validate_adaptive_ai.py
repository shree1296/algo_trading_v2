import sqlite3
import os

def validate_regime_distribution():
    """
    Phase 4 Validation: Ensures generated trade data has 
    meaningful PnL separation across regimes for AI training.
    """
    db_path = "backend/storage/trades.db"
    if not os.path.exists(db_path):
        print(f"❌ Error: Database not found at {db_path}. Run generate_trades.py first.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    query = """
    SELECT 
        regime, 
        ROUND(AVG(pnl), 2) as avg_pnl, 
        ROUND(AVG(probability), 2) as avg_prob, 
        COUNT(*) as count
    FROM trades 
    GROUP BY regime
    ORDER BY avg_pnl DESC;
    """

    print("\n" + "="*65)
    print("PHASE 4: ADAPTIVE AI VALIDATION (REGIME PERFORMANCE)")
    print("="*65)
    print(f"{'Regime':<18} | {'Avg PnL':<10} | {'Avg Prob':<10} | {'Count':<6}")
    print("-" * 65)

    cursor.execute(query)
    for row in cursor.fetchall():
        print(f"{row[0]:<18} | {row[1]:<10} | {row[2]:<10} | {row[3]:<6}")
    
    print("\n✅ Verification: TRENDING_BULL should be top, UNSTABLE should be bottom.")
    conn.close()

if __name__ == "__main__":
    validate_regime_distribution()