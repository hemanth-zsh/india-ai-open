# Zippto Night Owl — Late-Night Delivery Analytics

End-to-end analytics case study answering one core business question: **Are Zippto's midnight–4 AM ("Night Owl") orders making or losing money — and should the company keep, reshape, or cut the program?**

Built with **Python / Jupyter Notebook (`analysis.ipynb`)**, **SQL (`queries.sql`)**, and a theme-adaptive **Streamlit + Plotly dashboard (`app.py`)** that looks clean in **Light**, **Dark**, and **System** modes.

---

## Requirements & Dataset Setup (Start Here)

Before running the notebook or SQL queries locally, make sure you have:

- **Python 3.10+** and **Git**
- **Dashboard packages** (`requirements.txt`): `streamlit>=1.36.0`, `pandas>=2.0.0`, `plotly>=5.20.0`
- **Notebook / analysis packages:** `numpy`, `scipy`, `matplotlib`, `jupyter`
- **SQL engine (optional, for `queries.sql`):** **DuckDB** (recommended — zero server setup) or **PostgreSQL 14+**
- **Raw dataset** (excluded from Git via `.gitignore` because `orders.csv` is 36.9 MB and `cleaned_delivered_orders.csv` is 68.0 MB):
  - Download [`zippto_night_owl_v1.1.zip`](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) (or use your local `dataset.zip`).
  - Extract it into **`data/extracted/`** in the project root:
    ```text
    data/extracted/
    ├── orders.csv
    ├── customers.csv
    ├── stores.csv
    ├── riders.csv
    ├── experiment_assignment.csv
    ├── cost_rider_by_hour.csv
    ├── cost_sheet.json
    ├── README.md
    └── questions.md
    ```
  - `analysis.ipynb` automatically checks `data/extracted/`, `dataset.csv/`, `.`, and `/content`, so you do not need to edit any file paths.

---

## Repository Structure

```text
zippto-night-owl/
├── .gitignore                          # Excludes venv, raw datasets, and zip archives
├── README.md                           # Project summary, requirements & local run guide
├── app.py                              # Live Streamlit dashboard (Light/Dark/System adaptive)
├── requirements.txt                    # Dependencies for Streamlit dashboard
├── dashboard_data.json                 # Pre-aggregated 320-row cube (instant dashboard load)
├── analysis.ipynb                      # Full 46-cell Jupyter notebook (local-ready DATA_DIR)
├── analysis.py                         # Standalone Python script version of the analysis
├── queries.sql                         # Cleaned CTEs + all 12 business questions (PostgreSQL/DuckDB)
├── dashboard/
│   └── index.html                      # Standalone offline HTML dashboard
├── report/
│   └── zippto_night_owl_report.pdf     # 5-page executive PDF report & CFO memo
└── assets/
    ├── chart_unit_econ.png
    └── chart_novelty.png
```

---

## Project Summary

### Headline Verdict
Across the 56-night launch window (**28 Sep – 22 Nov 2026 IST**, Weeks 9–16), Night Owl delivered **29,343 orders** (`16.89%` of all orders) but **lost ₹631,513 (−₹21.52/order)** compared to **+₹97.17/order** during the day.

- **Unprofitable free-delivery experiment:** Pooled over 8 weeks, free delivery lifted night orders per user by **+14.85%** (`0.7467` vs. `0.6501`, driven by frequency `+12.97%`, not new-user conversion `p = 0.377`) with no AOV lift (`₹475.54` vs. `₹474.54`, `p = 0.707`). It cut variable margin by **−₹24.73/night order (−39.89%)** while weekly lift collapsed from **`+36.57%` (Week 9)** to **`−0.03%` (Week 16)**.
- **Under-utilized dark stores in smaller cities:** Fixed night store cost (**₹2,300/store-night**, `16 stores × 56 nights = ₹2,060,800`) hits **Hyderabad** (`22.59` ord/s-n, **−₹52.14/order**) and **Gurugram** (`23.39` ord/s-n, **−₹50.65/order**) twice as hard as **Bengaluru** (`44.96` ord/s-n) and **Mumbai** (`40.06` ord/s-n).
- **Recommended action (Week 17+):** Restore the **₹25 delivery fee** for all users, keep **Bengaluru** (4 stores, **+₹7.64/order** in steady-state control counterfactual) and **Mumbai** (near breakeven at **−₹1.11/order**; consider consolidating 4 → 3 night stores), and pause **Hyderabad** and **Gurugram** until demand clears ~37 orders/store-night.

### Data Quality Audit (M1)
| Check | Rows Affected | Fix Applied | Impact if Skipped |
| :--- | :--- | :--- | :--- |
| Raw `orders.csv` | `340,249` rows | Cleaned to `316,981` delivered, `10,005` refunded, `8,661` cancelled | Baseline (Weeks 1–16) |
| UTC timestamps (`legacy_pos`) | `102,224` (`30.04%`) | Convert `Z` timestamps to `Asia/Kolkata (+05:30)` | **`17,469`** rows flip across midnight |
| City name variants | `102,359` rows | Lowercase, trim, map aliases (`BLR`/`Bangalore`, `Bombay`, `Gurgaon`, `Hyd`) | Splits city rankings (`0` mismatches after fix) |
| Duplicate `order_id` pairs | `3,702` removed | Keep first per `order_id` after UTC & city fixes | Full-row `DISTINCT *` misses **`2,569`** dupes |
| QA test orders | `917` raw (`900` deduped) | Remove `is_test = True` (all `C_TEST_QA`) | Distorts counts, AOV, and conversion |
| Negative refund rows | `10,005` (`-R` suffix) | Linked back to delivered orders (mean `60.01%` of GMV) | Corrupts Net GMV and order counts |

### All 12 Business Questions
| # | Question | Verified Answer |
| :- | :--- | :--- |
| **Q1** | Delivered orders (16 weeks) | **316,981** |
| **Q2** | Net GMV by city since launch | #1 Bengaluru `₹3.21 Cr` · #2 Mumbai `₹2.92 Cr` · #3 Gurugram `₹1.70 Cr` · #4 Hyderabad `₹1.68 Cr` |
| **Q3** | Night share of orders since launch | **16.89%** (`29,343 / 173,726`) |
| **Q4** | AOV (GMV) Night vs. Day | Night **`₹475.08`** · Day **`₹575.30`** |
| **Q5** | On-time % Night vs. Day | Night **`80.31%`** · Day **`66.58%`** |
| **Q6** | Contribution margin / order | Night **`−₹21.52`** (`−₹631,513` total) · Day **`+₹97.17`** |
| **Q7** | Most negative night city | **Hyderabad `−₹52.14/order`** · Gurugram `−₹50.65` · Mumbai `−₹9.41` · Bengaluru `−₹1.77` |
| **Q8** | Night repeat rate (2+ night orders) | **85.72%** (`7,687 / 8,968` customers) |
| **Q9** | Refund rate (Night vs. Day) | Night **`2.72%`** · Day **`1.81%`** |
| **Q10** | Duplicate rows removed | **3,702** |
| **Q11** | Raw UTC rows (`legacy_pos`) | **102,224** |
| **Q12** | Experiment night orders / user | `free_delivery` **`0.7467`** vs. `control` **`0.6501`** (`+14.85%` lift) |

### Bonus & AI Judgment
- **Daytime halo / cannibalization (DiD):** `−0.0530` day orders/user (`p = 0.0889`, not statistically significant).
- **4-week demand forecast (W17–W20):** Linear trend `−51.6` orders/week (`R² = 0.705`, `p = 0.009`) → **`3,436` · `3,384` · `3,332` · `3,281`** night orders.
- **AI judgment (M7):** Verification caught two critical pitfalls — exact-row dedup missing `2,569` cross-system duplicates, and pooled experiment lift (`+14.85%`) hiding a full novelty collapse to `−0.03%` by Week 16.

---

## How to Run Locally

### 1. Set up Python environment
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install numpy scipy matplotlib jupyter duckdb
```

### 2. Run the Live Streamlit Dashboard
Works immediately using `dashboard_data.json` (no raw CSV required):
```bash
streamlit run app.py
```
Switch between **Light**, **Dark**, or **System** theme in Streamlit under **☰ Settings → Theme** — all cards, callouts, tabs, and Plotly charts adapt automatically.

### 3. Run the Jupyter Notebook (`analysis.ipynb`) or Python Script
After extracting the dataset into `data/extracted/`:
```bash
# Interactive notebook
jupyter notebook analysis.ipynb

# Or run the standalone script
python analysis.py
```

### 4. Run SQL Queries Locally (`queries.sql`)
**Option A — DuckDB (fastest, no database server required):**
```python
import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE raw_orders AS SELECT * FROM read_csv_auto('data/extracted/orders.csv')")
con.execute("CREATE TABLE experiment_assignment AS SELECT * FROM read_csv_auto('data/extracted/experiment_assignment.csv')")
con.execute("CREATE TABLE cost_rider_by_hour AS SELECT * FROM read_csv_auto('data/extracted/cost_rider_by_hour.csv')")

with open("queries.sql") as f:
    sql = f.read()
print(con.execute(sql).df())
```

**Option B — PostgreSQL (`psql`):**
```bash
createdb zippto
# Load orders.csv -> raw_orders, experiment_assignment.csv -> experiment_assignment, cost_rider_by_hour.csv -> cost_rider_by_hour
psql -d zippto -f queries.sql
```

---

## Push to GitHub & Deploy Live

```bash
git init
git add .
git commit -m "Zippto Night Owl: notebook, SQL queries, PDF report, and theme-adaptive Streamlit dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

live interactive dashboard :https://india-ai-open-4ccjdupnrz2qru63lzjd97.streamlit.app/
report document with 

Deploy the live dashboard on [share.streamlit.io](https://www.google.com/search?q=https%3A%2F%2Fshare.streamlit.io) by selecting your repo, branch `main`, and main file path `app.py`.
