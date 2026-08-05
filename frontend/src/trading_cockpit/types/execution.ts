/** Execution and bot log types */

export interface BotLogEntry {
  /** Timestamp */
  timestamp: string;
  /** Category: MARKET_FEED | SCANNER | SIGNAL | EXECUTION | LEARNING | BROKER | WARNING | ERROR */
  category: string;
  /** Log message */
  message: string;
  /** Log level */
  level: 'INFO' | 'SUCCESS' | 'WARNING' | 'ERROR';
}
