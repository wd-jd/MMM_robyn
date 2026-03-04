# Robyn MMM Interactive Platform

This repository now includes a **no-install web UI** so you can run the interface even when Python package installation is blocked.

## Fastest way to run the UI (no pip install)

```bash
python serve_ui.py
```

Open:

- `http://localhost:8080/index.html`

## What this UI does

- Upload your MMM CSV.
- Map columns for Robyn inputs (`date_var`, `dep_var`, media, organic, context).
- Configure Robyn controls (`adstock`, `prophet_vars`, iterations, trials, Pareto fronts).
- Validate key constraints before export.
- Download:
  - Robyn config JSON
  - Robyn-compatible R script using:
    1. `robyn_inputs`
    2. `robyn_run`
    3. `robyn_outputs`


## After downloading config JSON: how to see results

`*_config.json` is only your model configuration (input settings). It does **not** contain modeling outputs by itself.

To see Robyn results:

1. Download both files from the UI:
   - `*_config.json`
   - `*_robyn_run.R`
2. Put your CSV in the same working folder.
3. Run the R script in an environment with Robyn installed:

```bash
Rscript your_file_robyn_run.R
```

4. Open the generated output folder (`artifacts/<csv_name>_robyn_output`) to view exported charts and tables.
5. Optional in this UI: upload the generated `run_status.json` in step 5 to confirm run status and output directory.

## Running the generated model

The browser UI generates the artifacts. To run modeling and outputs exactly with Robyn, run the exported `.R` script in an environment with:

- R installed
- Robyn R package installed

## Optional Streamlit app (previous version)

If you prefer Streamlit and can install packages:

```bash
pip install -r requirements.txt
streamlit run app.py
```
