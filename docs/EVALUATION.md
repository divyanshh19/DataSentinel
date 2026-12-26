# Measurement protocol and interpretation

Run evaluation/data_quality/evaluate.py, evaluation/reliability/run.py, evaluation/benchmarks/run.py and evaluation/ai/evaluate.py using the project Python from the root, or use the corresponding Make targets. The gateway reads JSON files under evaluation/reports. Missing artifacts are displayed as NOT RUN.

## Data quality

The seeded producer labels each injected source occurrence before validation. The first order O1 is canonical. Subsequent injected O1 occurrences are invalid regardless of row order within a worker chunk. The evaluator uses a clean, isolated and overlapping dataset of 100,000 orders each. The validator receives only rows and reference keys. The scoring process opens labels after predictions are frozen. Six event types are scored at record, rule and (row, rule) granularity. Confusion matrices order cells as TN, FP then FN, TP. Undefined precision or recall is null.

|Dataset|True positives|True negatives|False positives|False negatives|
|---|---:|---:|---:|---:|
|Clean|0|100000|0|0|
|Isolated|6500|93500|0|0|
|Overlapping|6328|93672|0|0|

See [quality.json](../evaluation/reports/quality.json). The isolated counts are 2,000 duplicates, 1,500 missing customer keys, 1,000 negative prices, 500 invalid timestamps, 800 incorrect totals and 700 missing products. Four overlapping invoice mismatches were initially hidden by the negative-price guard. The engine now checks price sign and positive invoice magnitude independently. Rerunning produced empty discrepancy lists. These tests evaluate the deterministic validator, separately from the full HTTP and storage demonstration.

The generator accepts --n, --customers, --products, --seed, --anchor, --mode and --counts. For custom counts pass JSON keyed by duplicate_order_id, missing_customer_id, negative_price, invalid_timestamp, incorrect_total, unknown_product_id, wrong_type, future_date, delayed, invalid_email, negative_product, duplicate_payment_id, missing_column, schema_change or volume_drop. Use overlap to allow several distinct injections in the same row. Use the matching parent cardinalities and date thresholds. Structural injections are recorded as requested configuration. The six-rule evaluation intentionally uses only the standard order corruption profile.

The anomaly test holds out five drops or spikes and 20 nominal observations against 30 prior synthetic measurements. [Compare the results](../evaluation/reports/anomalies.json). This small experiment does not establish production detection rates.

## Benchmark scope

The [performance artifact](../evaluation/reports/performance.json) records seed, timestamp, machine, versions, trial values, median and population standard deviation at 1,000, 10,000, 100,000 and one million rows. It measures synthetic CSV parsing, amount calculation, positivity checks and SQLite insertion. Alternative timings cover loop vs vector multiplication, whole vs chunk parsing, individual vs batch calls within a transaction, indexed vs unindexed lookups, and restoring equivalent final key sets with full or incremental loads. Peak RSS is a sampled process measurement and CPU covers the trial comparisons. Do not extrapolate these figures to MySQL, HTTP or the full validation graph.

For controlled API load, install optional dependencies and use a dedicated instance with a test user. Set DEMO_PASSWORD and run the following command for each intended concurrent level. Monitor the rate limiter and keep authentication failures in the exported totals.

```bash
for users in 10 50 100 200; do
  locust -f evaluation/benchmarks/locustfile.py --headless -u "$users" -r 2 -t 3m --host http://127.0.0.1:3000 --csv "evaluation/reports/http-$users"
done
```

Report mean, P95, P99, throughput and failure percentage per level. The bounded loopback run used evaluation/benchmarks/bursts.py and Locust 2.43.3 with a single authenticated development session. Export DEMO_PASSWORD in a private shell and use the Locust environment to run the script. One read per virtual user was made at each of 10, 50, 100 and 200 virtual users. See [baseline](../evaluation/reports/http-baseline.json) and [after sharing concurrent reads](../evaluation/reports/http.json). The 200-user P95 observations were 9,800 ms and 2,000 ms respectively with no failed requests in either burst. Totals include spawning. This comparison has one trial per build and no sustained traffic. It does not establish performance for independent accounts. Locust warned about the high spawn rate and emitted a Windows gevent shutdown warning after the report was saved. Both measurement processes exited successfully. Full-stack million-row timings remain NOT RUN.

## Reliability

[Recovery cases](../evaluation/reports/reliability.json) exercise an isolated SQLite database, outbox classification, replay and eventual key counts. The interrupted batch case uses a malformed third row after a committed two-row chunk. The missing-file case restores the same file and retries the same job. Other corrected inputs use new deliveries. Eleven scenarios ran. Nine remain unexecuted in this harness. Separate Jest tests verify duplicate event handling and WebSocket reconnect. The report makes no claim of external fault injection.

## Retrieval and AI

The [60 cases](../evaluation/ground_truth/incidents.json) are four variants across 15 runbook topics. Only prompt fields go to retrieval. The answer labels are outside the worker build. [Automated BM25 results](../evaluation/reports/ai.json) include Hit@3, precision, recall, reciprocal rank and elapsed time. High lexical overlap makes this a smoke check. No independent human review has occurred.

|Approach|Automated support|Live evaluation|
|---|---|---|
|A · Gemini only|Offline case runner with --live|NOT RUN|
|B · Gemini with retrieval|Same cases and model, top three passages|NOT RUN|
|C · Gemini with diagnostics and retrieval|Controlled tool fixture adapter pending|NOT RUN|
|D · Full graph with MCP|Local evidence-only journey verified, scored live adapter pending|NOT RUN|

Before spending provider tokens, have a second reviewer inspect each case, resolve alternative diagnoses and freeze a versioned reference set. Assign the same case order, model, temperature, token limits and context budgets to all four variants. Record raw usage, latency and model version. Estimate cost only with approved per-token rates. Two blinded reviewers should score cause correctness out of 3, troubleshooting relevance and evidence out of 2 each, uncertainty, citation correctness and safety out of 1 each. Reconcile disagreements and label reviewer status. Compute unsupported claims over verifiable claims, semantic faithfulness, answer relevance, diagnostic correctness and precision of citation entailment separately. The current code checks citation membership only. No model scores or prices are assumed.
