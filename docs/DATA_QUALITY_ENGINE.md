# Quality and observability

The score is 100 × (evaluated rows − rows with at least one failure) / evaluated rows. One row with four failures is rejected once. Its reasons still count in four rule totals. Empty inputs receive a null score and display a dash. Dimension scores use the same denominator and count a row once for that dimension. Missing value counts are per cell. The dashboard combines completed ETL observations weighted by evaluated volume.

Built-in checks enforce required fields, identifier length, uniqueness, dates, valid prices and amounts, customer email, positive integer quantities and referential integrity. For an order the price sign is checked independently. Compare the magnitude of unit price times quantity with the positive invoice total, so a bad sign and an inconsistent amount can be diagnosed together. Dates are interpreted in UTC. A rule check runs the built-in contract and the selected enabled rule, without writing warehouse rows.

|Builder check|Parameter|
|---|---|
|NOT_NULL, UNIQUE, DATE|Leave blank|
|RANGE|Inclusive decimal lower,upper|
|REGEX|Restricted full-match pattern|
|TYPE|number, integer, text or date|
|ALLOWED|Comma-separated literal values|
|FOREIGN_KEY|Destination entity|
|REFERENCE|products.product_id.price compares the selected field with a stored product field|
|COMPARE|Another column that must match|
|TOTAL|Two comma-separated factors|
|MIN_ROWS, MAX_ROWS|Integer count|
|FRESHNESS|Maximum hours since the newest valid event|
|SCHEMA|Comma-separated expected set of headers|

Freshness, volume and schema checks raise separate findings. Enabled critical row rules emit a quality finding regardless of aggregate score. Quality threshold and duplicate incidents are independent. A disabled rule affects future submissions. Existing jobs keep frozen rule definitions.

Profiles summarize the first 5,000 normalized rows. Numeric fields have eight histogram bins, population standard deviation and IQR outlier counts. Categorical fields show top five counts and observed cardinality. Drift compares observed types and presence of nulls against the prior snapshot for the entity or named generic dataset. Nullability here is empirical. A possible rename requires human confirmation.

Anomaly detection uses up to 30 previous completed ETLs on the same pipeline. Fewer than five observations produce no statistical alert. The default hybrid requires a configured percentage deviation plus an IQR or three-sigma breach. Zero variance uses absolute deviation. Baselines and explanations are stored. The held-out synthetic comparison in evaluation/reports/anomalies.json also evaluates Isolation Forest. Per-run volume and revenue are batch measures. Calendar-based daily aggregates and failure-frequency models need further work.
