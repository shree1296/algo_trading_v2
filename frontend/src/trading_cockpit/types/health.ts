/** System health types for the System Health Ribbon */

export interface SystemHealth {
  /** Market feed status */
  marketFeed: HealthStatus;
  /** Broker connection status */
  broker: HealthStatus;
  /** Execution engine status */
  execution: HealthStatus;
  /** Learning module status */
  learning: HealthStatus;
  /** Pipeline latency status */
  latency: HealthStatus;
  /** Event bus status */
  eventBus: HealthStatus;
  /** Database status */
  database: HealthStatus;
  /** CPU utilization status */
  cpu: HealthStatus;
  /** Memory utilization status */
  memory: HealthStatus;
}

export type HealthStatus = 'GREEN' | 'YELLOW' | 'RED';
