# Inventory API: Task 01, Specify endpoints
Simulated practice project. All data is synthetic.

## Tools and setup
Python 3.8 or newer, standard library only. Nothing to install.

    python app.py          # start the server (python3 on macOS/Linux)
    python run_tests.py    # run 13 cases, regenerate evidence/

## Files
- Input: `data/practice-data.csv`
- Output: `API_CONTRACT.md` (main deliverable)
- Code: `app.py`, `run_tests.py`
- Evidence: `evidence/validation-results.csv`, `test-log.txt`, `import-report.json`

## Workflow (original to output)
1. Read the brief and CSV; found 24 rows but only 8 unique SKUs.
2. Defined the item fields, routes and status codes in the contract.
3. Implemented the contract; import keeps the first row per SKU and records the rest.
4. Ran the tests, which call the running server and record observed results.

## Assumptions
- SKU is the unique key. The repeated rows conflict and have no timestamp, so the first one wins.
- Low stock means quantity <= reorder_level.
- `role` is a stored data field, not a permission.
- Port 8000 (change with `python app.py 8001`).

## Limitations
- Data is held in memory; changes are lost on restart. The CSV is never modified.
- No authentication, pagination or DELETE. Local practice use only, not production.
