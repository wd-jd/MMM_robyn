import json
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Robyn MMM Interactive Platform", layout="wide")

st.title("Robyn MMM Interactive Platform")
st.caption(
    "Build, validate, and export a Meta Robyn-compatible modeling workflow with flexible input controls."
)

with st.expander("How this maps to the official Robyn flow", expanded=False):
    st.markdown(
        """
This app follows the same high-level Robyn sequence published in the official repository:
1. **Prepare inputs** (`robyn_inputs`)
2. **Train model candidates** (`robyn_run`)
3. **Generate outputs** (`robyn_outputs`) including Pareto model selection and diagnostics

If your environment has **R + Robyn** installed, this app can generate and execute an R script to produce Robyn outputs.
"""
    )



def _safe_filename(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in name)
    return cleaned.strip("_") or "robyn_input"


def _to_r_vector(values: list[str]) -> str:
    if not values:
        return "c()"
    quoted = ", ".join(f'"{v}"' for v in values)
    return f"c({quoted})"


def generate_robyn_script(config: dict, csv_path: str, output_dir: str) -> str:
    return f'''library(Robyn)\nlibrary(jsonlite)\n\ninput_df <- read.csv("{csv_path}")\ndir.create("{output_dir}", showWarnings = FALSE, recursive = TRUE)\n\nInputCollect <- robyn_inputs(\n  dt_input = input_df,\n  dt_holidays = Robyn::dt_prophet_holidays,\n  date_var = "{config['date_var']}",\n  dep_var = "{config['dep_var']}",\n  dep_var_type = "{config['dep_var_type']}",\n  prophet_vars = {_to_r_vector(config['prophet_vars'])},\n  prophet_country = "{config['prophet_country']}",\n  paid_media_vars = {_to_r_vector(config['paid_media_vars'])},\n  paid_media_spends = {_to_r_vector(config['paid_media_spends'])},\n  organic_vars = {_to_r_vector(config['organic_vars'])},\n  context_vars = {_to_r_vector(config['context_vars'])},\n  adstock = "{config['adstock']}"\n)\n\nOutputModels <- robyn_run(\n  InputCollect = InputCollect,\n  cores = {config['cores']},\n  iterations = {config['iterations']},\n  trials = {config['trials']}\n)\n\nOutputCollect <- robyn_outputs(\n  InputCollect,\n  OutputModels,\n  pareto_fronts = {config['pareto_fronts']},\n  plot_folder = "{output_dir}",\n  export = TRUE\n)\n\nwrite_json(list(status = "ok", output_dir = "{output_dir}"), file.path("{output_dir}", "run_status.json"), auto_unbox = TRUE, pretty = TRUE)\n'''


uploaded = st.file_uploader("Upload your MMM dataset (CSV)", type=["csv"])

if uploaded is None:
    st.info("Upload a CSV to start configuring the Robyn workflow.")
    st.stop()

try:
    df = pd.read_csv(uploaded)
except Exception as exc:
    st.error(f"Could not parse CSV: {exc}")
    st.stop()

if df.empty:
    st.error("The uploaded dataset is empty.")
    st.stop()

st.subheader("Dataset Preview")
st.dataframe(df.head(50), use_container_width=True)

columns = list(df.columns)

st.subheader("1) Robyn Input Configuration")
left, right = st.columns(2)

with left:
    date_var = st.selectbox("Date column", columns)
    dep_var = st.selectbox("Dependent variable (target)", columns)
    dep_var_type = st.selectbox("Dependent variable type", ["revenue", "conversion"])
    paid_media_spends = st.multiselect("Paid media spend columns", columns)
    paid_media_vars = st.multiselect(
        "Paid media exposure columns (impressions/clicks)", columns
    )

with right:
    organic_vars = st.multiselect("Organic variable columns", columns)
    context_vars = st.multiselect("Context/control columns", columns)
    prophet_vars = st.multiselect(
        "Prophet components",
        ["trend", "season", "holiday", "weekday", "monthly"],
        default=["trend", "season", "holiday"],
    )
    prophet_country = st.text_input("Prophet country code", value="US")
    adstock = st.selectbox("Adstock type", ["geometric", "weibull_cdf", "weibull_pdf"])

st.subheader("2) Training Controls")
c1, c2, c3, c4 = st.columns(4)
cores = c1.number_input("CPU cores", min_value=1, value=4, step=1)
iterations = c2.number_input("Iterations", min_value=500, value=2000, step=500)
trials = c3.number_input("Trials", min_value=1, value=5, step=1)
pareto_fronts = c4.number_input("Pareto fronts", min_value=1, value=3, step=1)

config = {
    "date_var": date_var,
    "dep_var": dep_var,
    "dep_var_type": dep_var_type,
    "paid_media_spends": paid_media_spends,
    "paid_media_vars": paid_media_vars,
    "organic_vars": organic_vars,
    "context_vars": context_vars,
    "prophet_vars": prophet_vars,
    "prophet_country": prophet_country,
    "adstock": adstock,
    "cores": int(cores),
    "iterations": int(iterations),
    "trials": int(trials),
    "pareto_fronts": int(pareto_fronts),
}

st.subheader("3) Validation")
issues = []
if not paid_media_spends:
    issues.append("At least one paid media spend column is required.")
if not paid_media_vars:
    issues.append("At least one paid media exposure column is required.")
if len(paid_media_spends) != len(paid_media_vars):
    issues.append("Paid media spends and paid media exposure lists must have same length.")
if date_var == dep_var:
    issues.append("Date and dependent variable should not be the same column.")

if issues:
    for item in issues:
        st.warning(item)
else:
    st.success("Configuration looks valid for a Robyn run.")

st.subheader("4) Export and Run")
run_enabled = len(issues) == 0

workspace = Path("artifacts")
workspace.mkdir(exist_ok=True)
base_name = _safe_filename(Path(uploaded.name).stem)

csv_out = workspace / f"{base_name}.csv"
config_out = workspace / f"{base_name}_config.json"
r_script_out = workspace / f"{base_name}_robyn_run.R"
output_dir = workspace / f"{base_name}_robyn_output"

df.to_csv(csv_out, index=False)
config_out.write_text(json.dumps(config, indent=2))
r_script_out.write_text(generate_robyn_script(config, str(csv_out), str(output_dir)))

st.download_button(
    "Download Robyn config JSON",
    data=config_out.read_bytes(),
    file_name=config_out.name,
    mime="application/json",
)
st.download_button(
    "Download generated Robyn R script",
    data=r_script_out.read_bytes(),
    file_name=r_script_out.name,
    mime="text/x-r",
)

with st.expander("Generated R script preview", expanded=False):
    st.code(r_script_out.read_text(), language="r")

if st.button("Run Robyn locally (requires R + Robyn)", disabled=not run_enabled):
    cmd = ["Rscript", str(r_script_out)]
    st.write("Running:", " ".join(cmd))
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
        st.text_area("R stdout", completed.stdout, height=220)
        st.text_area("R stderr", completed.stderr, height=220)
        if completed.returncode == 0:
            st.success(f"Robyn run completed. Outputs are in: {output_dir}")
            if output_dir.exists():
                files = sorted([p.name for p in output_dir.glob("**/*") if p.is_file()])
                st.write("Generated files:")
                st.write(files)
        else:
            st.error("Robyn run failed. Ensure R and the Robyn package are installed.")
    except FileNotFoundError:
        st.error("Rscript not found. Install R and Robyn, then rerun.")

st.markdown("---")
st.caption("Tip: Keep this app and your Robyn R environment in the same project for reproducible MMM workflows.")
