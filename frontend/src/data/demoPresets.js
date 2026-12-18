export const DEMO_INCIDENT_INITIAL = {
  title: 'Checkout API returning HTTP 504 Gateway Timeout',
  service: 'checkout-api',
  environment: 'production',
  severity: 'critical',
  symptoms:
    'Ingress reports 504 Gateway Timeout on POST /v2/checkout/confirm. p99 latency jumped from 140ms to 30.2s. Application threads are blocked waiting on distributed lock acquisition; Redis Sentinel logs show +odown master checkout-redis with quorum not reached.',
  recent_changes: 'Scaled checkout-worker deployment from 6 to 12 pods 25 minutes ago.',
  tags: ['checkout', 'timeout', 'redis-sentinel', 'p99-spike'],
  auto_investigate: true,
}

export const DEMO_FAILED_ATTEMPT = {
  action_taken: 'Increased PostgreSQL connection pool max_connections from 100 to 300 and restarted checkout-api pods',
  outcome: 'failed',
  observation:
    'DB CPU and active connections remained under 25%; HTTP 504 timeouts resumed within 20 seconds after pod restart.',
  author: 'oncall-sre',
}

export const DEMO_RESOLUTION = {
  root_cause:
    'One of three Redis Sentinel nodes was evicted during node autoscaling, leaving quorum=2 unreachable after network blip and freezing distributed lock failover.',
  winning_fix:
    'Restored the 3rd Redis Sentinel instance, verified quorum=2 across 3 sentinels, and forced manual sentinel failover to promote healthy replica.',
  resolution_summary:
    'Distributed lock acquisition recovered immediately; checkout p99 latency returned to 135ms and 504 error rate dropped to 0%.',
  failed_attempts_summary:
    'Increasing PostgreSQL max_connections and restarting checkout-api pods failed because the bottleneck was Redis Sentinel failover quorum, not Postgres.',
  prevention_notes:
    'Add PodDisruptionBudget minAvailable=2 for redis-sentinel StatefulSet and alert on sentinel_running_slaves < 3.',
}

export const DEMO_INCIDENT_FOLLOWUP = {
  title: 'Order confirmation endpoint hanging for 30+ seconds for shoppers',
  service: 'checkout-api',
  environment: 'production',
  severity: 'critical',
  symptoms:
    'Customers see an endless spinner when placing an order. Worker pods show blocked coroutines waiting to acquire distributed cache mutex / session state lock after an underlying cluster node replacement.',
  recent_changes: 'Cluster autoscaler replaced one cache node 10 minutes ago.',
  tags: ['checkout', 'latency', 'cache-lock'],
  auto_investigate: true,
}
