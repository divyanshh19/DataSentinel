# Five-minute interview demo

Before starting, prepare both datasets and run the loader. The complete fixture generator defaults to 100,000 orders. These commands use a short demonstration workload.

```powershell
.\.venv\Scripts\python.exe datasets/generators/generate.py --mode clean --n 1000 --customers 100 --products 20
.\.venv\Scripts\python.exe datasets/generators/generate.py --mode corrupted --n 1000 --customers 100 --products 20
.\.venv\Scripts\python.exe scripts/demo.py
```

The script uses HTTP for login, upload, pipeline creation, validation and repeat execution. It creates fresh batch history on each invocation. The generated CSV files are under datasets/clean and datasets/corrupted. The manifest lives outside the upload directory.

|Time|Demonstration|
|---|---|
|0:00–0:45|Sign in to the development workspace and open Overview. Explain that cards reflect persisted job observations.|
|0:45–1:30|In Pipelines inspect the clean Order intake run. Show the two parent loads, staged count, 1,000 passed rows and matched keys.|
|1:30–2:15|Select the corrupted order run in Data Quality. Show 65 quarantined records and 93.5% quality. Inspect original values and separate rule counts.|
|2:15–3:15|Open the duplicate incident. Start an investigation and show MCP tool names, sanitized evidence and versioned runbooks. Identify the actual provider mode.|
|3:15–4:00|Review the recommendations. Approve the draft after checking its sources. Select the clean orders pipeline and run it again. Verify positive matched counts and zero new inserts.|
|4:00–4:35|Resolve the incident with a note referencing the recovery run. Open the history and export the saved investigation through Reports.|
|4:35–5:00|Show measured evaluation reports and export performance JSON. If monitoring is running, open the pipeline health dashboard and verify scrape times.|

For a fresh custom example, upload a CSV with headers code,amount into records. Create a RANGE rule on amount with parameter 0,100, then create a pipeline and run it. A negative amount produces a quarantine record. Upload a corrected copy under a new delivery and compare runs. The built-in order demo uses a separate clean delivery as its correction.
