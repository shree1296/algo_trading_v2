import Header from "./Header/Header";
import { AppLayout } from "./Layout/AppLayout";

import CurrentDecisionCard from "./components/CurrentDecisionCard";
import WinningEdgeCard from "./components/WinningEdgeCard";
import PortfolioCard from "./components/PortfolioCard";

import BotLog from "./BotLog/BotLog";
import Latency from "./components/Latency";
import RecentTrades from "./RecentTrades/RecentTrades";

import styles from "./DashboardV2FirstViewport.module.css";

export default function DashboardV2() {
  return (
    <AppLayout
      Header={<Header />}
      main={
        <div className={styles.viewportGrid}>
          <div className={styles.main}>
            <div className={styles.mainInner}>
              {/* =======================================================
                   TOP DASHBOARD CARDS
              ======================================================== */}

              <div className={styles.topCards}>
                <div className={styles.cardWrapper}>
                    <CurrentDecisionCard />
                </div>

                <div className={styles.cardWrapper}>
                  <WinningEdgeCard />
                </div>

                <div className={styles.cardWrapper}>
                  <PortfolioCard />
                </div>
              </div>

              {/* =======================================================
                   BOTTOM ROW — 3-col grid
                   Bot Run Log | Latency | Recent Executions
              ======================================================== */}

              <div className={styles.bottomRow}>
                <div className={styles.panelWrapper}>
                  <BotLog />
                </div>

                <div className={styles.panelWrapper}>
                  <Latency />
                </div>

                <div className={styles.panelWrapper}>
                  <RecentTrades />
                </div>
              </div>
            </div>
          </div>
        </div>
      }
    />
  );
}
