# ism2411-_lab14
Cleans `data/messy_sales.csv` (4,800 raw sales rows) into `data/clean_sales.csv`: it standardizes column names, handles missing values, fixes data types, removes duplicates and placeholder quantities, and adds a `revenue` column.

## How to run

From the repo root:

```bash
python clean.py
```

Requires Python 3 and pandas 2.0 or newer (`pip install pandas`).

## Files

- `clean.py`: the cleaning script, with my reflection answers in the comment block at the top
- `data/messy_sales.csv`: the raw input
- `data/clean_sales.csv`: the cleaned output, made by running the script
