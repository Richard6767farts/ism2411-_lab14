"""
ISM2411 - Module 14 Lab: Clean a Messy Sales CSV

Run from the repo root:
    python clean.py

Input : data/messy_sales.csv   (raw export, 4,800 rows x 7 columns)
Output: data/clean_sales.csv   (cleaned, ~4,700 rows x 8 columns)

=====================================================================
REFLECTION
=====================================================================
1. Most ambiguous decision (drop, fill, or flag)?
   Filling missing quantity_sold with the mean. A blank quantity could
   mean "data entry was skipped" (mean is a fair guess) or "the order
   was cancelled / nothing shipped" (the true value is 0). Filling with
   the mean invents a sale that may never have happened. To decide
   confidently I would want the order-status field from the source
   system (shipped / cancelled / returned) or the matching invoice.
   Dropping rows with bad dates is a close second: those orders were
   real, so dropping them understates revenue. I would ask the data
   owner whether the date can be recovered from the invoice system.

2. Would someone unfamiliar with the data understand each decision?
   I rewrote my comments so each one says WHY, not just WHAT - e.g.
   "drop rows missing order_id because without an ID we cannot tell a
   real order from a duplicate or a blank line", instead of "drop rows
   with missing order_id".

3. What did describe() reveal that I didn't expect?
   - quantity_sold had a max of 9,999, which is far above every other
     order and is clearly a typed placeholder, not a real sale.
   - unit_price (and therefore revenue) had negative minimums. At first
     these looked like errors, but they are returns/refunds.
   - quantity_sold had a minimum of 0, i.e. orders that sold nothing.
   - The mean quantity was pulled well above the median by the 9,999
     placeholders, showing how one bad value distorts an average.
=====================================================================
"""

import pandas as pd

RAW_PATH = "data/messy_sales.csv"
CLEAN_PATH = "data/clean_sales.csv"
PLACEHOLDER_QTY = 9999


def section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# ---------------------------------------------------------------------
# Exercise 1 - Inspect
# ---------------------------------------------------------------------
section("Exercise 1: Inspect")
df = pd.read_csv(RAW_PATH)
print(df.head())
df.info()
print("\nMissing values per column:")
print(df.isnull().sum())

# Data quality issues found during inspection:
#   1. Column names have spaces and capital letters ("Order ID"), which
#      makes them awkward to type and easy to misspell in code.
#   2. "Unit Price" is stored as text ("$1,329.99", "-$78.99") because of
#      the dollar signs and commas, so we cannot do math on it yet.
#   3. "Order Date" mixes formats (2025-01-01, 03/14/2025,
#      "February 10 2025") and contains junk ("TBD", "00/00/0000",
#      impossible dates like 2025-02-30) and blanks.
#   4. Some rows are missing order_id, order_date, quantity_sold,
#      region, or customer_id.
#   5. Duplicate rows exist (the same order appears more than once).
#   6. quantity_sold contains 9,999 placeholder values and some zeros.


# ---------------------------------------------------------------------
# Exercise 2 - Standardize column names
# ---------------------------------------------------------------------
section("Exercise 2: Column names")
# lowercase + underscores so every column can be referenced the same,
# predictable way (df["unit_price"]) without quoting spaces.
df.columns = (
    df.columns.str.strip()
    .str.lower()
    .str.replace(r"[^a-z0-9]+", "_", regex=True)
    .str.strip("_")
)
print(list(df.columns))
expected = ["order_id", "order_date", "product_category", "region",
            "unit_price", "quantity_sold", "customer_id"]
assert list(df.columns) == expected, f"Unexpected columns: {list(df.columns)}"


# ---------------------------------------------------------------------
# Exercise 3 - Missing values
# ---------------------------------------------------------------------
section("Exercise 3: Missing values")
print("Shape before:", df.shape)

# Treat whitespace-only cells as missing too, otherwise they slip past
# isnull() and look like real values.
df = df.replace(r"^\s*$", pd.NA, regex=True)

# DROP rows missing order_id: without an ID we cannot tell a real order
# from a duplicate or a stray blank line, and we cannot trace it back
# to the source system. Guessing an ID would be inventing data.
# DROP rows missing order_date: every time-based report (monthly sales,
# trends) needs a date, and there is no reasonable way to guess one.
df = df.dropna(subset=["order_id", "order_date"])

# FILL quantity_sold with the mean: only a small share of rows are blank,
# so a typical value keeps those orders (and their prices) in the data
# instead of throwing them away. The 9,999 placeholders are excluded
# from the mean because they would inflate it far above a normal order.
# Rounded to a whole number because you can't sell 3.7 units.
df["quantity_sold"] = pd.to_numeric(df["quantity_sold"], errors="coerce")
real_qty = df.loc[df["quantity_sold"] != PLACEHOLDER_QTY, "quantity_sold"]
qty_fill = round(real_qty.mean())
print(f"Filling {df['quantity_sold'].isna().sum()} missing quantity_sold "
      f"values with mean = {qty_fill}")
df["quantity_sold"] = df["quantity_sold"].fillna(qty_fill)

# region / customer_id are labels, not numbers, so a mean makes no sense.
# Mark them "Unknown" rather than drop: the sale and its revenue are
# still real even if we don't know who or where.
df["region"] = df["region"].fillna("Unknown")
df["customer_id"] = df["customer_id"].fillna("Unknown")
# (unit_price is still text here; its gaps are handled in Exercise 4
#  right after it becomes a number.)

print("Shape after:", df.shape)


# ---------------------------------------------------------------------
# Exercise 4 - Fix data types
# ---------------------------------------------------------------------
section("Exercise 4: Types")
raw_dates = df["order_date"].astype(str).str.strip()

# Lab-specified conversion: pandas infers ONE format from the data, so any
# date written differently (03/14/2025, "March 5 2025") becomes NaT along
# with true junk (TBD, 00/00/0000, 2025-02-30).
df["order_date"] = pd.to_datetime(raw_dates, errors="coerce")
nat_count = df["order_date"].isna().sum()
print(f"order_date values that became NaT: {nat_count}")

# Many of those NaTs are real dates in another format. Re-parse only the
# failed ones, allowing mixed formats, so we don't throw away genuine
# orders. Junk like "TBD" or 2025-02-30 still fails and stays NaT.
failed = df["order_date"].isna()
df.loc[failed, "order_date"] = pd.to_datetime(
    raw_dates[failed], format="mixed", errors="coerce"
)
still_nat = df["order_date"].isna().sum()
print(f"Recovered from other formats: {nat_count - still_nat}; "
      f"still unparseable (junk dates): {still_nat}")
# Drop the junk dates for the same reason as missing dates in Exercise 3:
# a placeholder like "TBD" is effectively a missing date.
df = df.dropna(subset=["order_date"])

# unit_price: remove "$" and "," so the text can become a number. The
# minus sign is kept so returns stay negative.
df["unit_price"] = (
    df["unit_price"].astype(str)
    .str.replace(r"[$,\s]", "", regex=True)
)
df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").astype(float)
# Fill any missing price with the mean price of the same product category,
# because a pen and a laptop have very different "typical" prices.
missing_price = df["unit_price"].isna().sum()
if missing_price:
    print(f"Filling {missing_price} missing unit_price values with category mean")
    df["unit_price"] = df["unit_price"].fillna(
        df.groupby("product_category")["unit_price"].transform("mean")
    ).round(2)

# quantity_sold: whole units only, so store as int.
df["quantity_sold"] = df["quantity_sold"].round().astype(int)

# revenue = what the line item was worth; negative for returns.
df["revenue"] = (df["unit_price"] * df["quantity_sold"]).round(2)

print(df.dtypes)


# ---------------------------------------------------------------------
# Exercise 5 - Duplicates
# ---------------------------------------------------------------------
section("Exercise 5: Duplicates")
dup_count = df.duplicated().sum()
print("Duplicate rows:", dup_count)
# Exact duplicate rows are the same order recorded twice (e.g. an export
# glitch). Keeping them would double-count revenue, so keep the first.
if dup_count:
    df = df.drop_duplicates().reset_index(drop=True)
print("Shape after removing duplicates:", df.shape)


# ---------------------------------------------------------------------
# Exercise 6 - Describe and investigate
# ---------------------------------------------------------------------
section("Exercise 6: Describe")
print(df.describe())

# Suspicious statistics and likely business explanations:
#   1. quantity_sold max = 9,999. No other order comes close, so this is
#      a placeholder someone typed when the real quantity was unknown
#      (a common "fill it in later" habit), not a real bulk order.
#   2. unit_price / revenue min is negative. These are returns or
#      refunds booked as negative prices. They are real money leaving
#      the business, so they are KEPT - dropping them would overstate
#      net revenue.
#   3. quantity_sold min = 0. Likely cancelled orders or quotes that
#      never converted. They add $0 revenue, so they are kept (they
#      don't distort totals) but would be worth asking about.
#   4. Very high unit prices (e.g. Electronics above $1,500) are
#      plausible for premium items like laptops, so they are kept.

placeholder_rows = (df["quantity_sold"] == PLACEHOLDER_QTY).sum()
print(f"\nRows with placeholder quantity_sold = {PLACEHOLDER_QTY}: {placeholder_rows}")
# DROP placeholder rows: we don't know the true quantity, and 9,999 units
# multiplied by any price creates huge fake revenue that would swamp
# every total, average, and chart built from this data.
df = df[df["quantity_sold"] != PLACEHOLDER_QTY].reset_index(drop=True)
print("Shape after dropping placeholders:", df.shape)
print(f"Negative-revenue rows kept as returns: {(df['revenue'] < 0).sum()}")
print(df.describe())


# ---------------------------------------------------------------------
# Exercise 7 - Save and verify
# ---------------------------------------------------------------------
section("Exercise 7: Save")
df.to_csv(CLEAN_PATH, index=False)

check = pd.read_csv(CLEAN_PATH, parse_dates=["order_date"])
print("Reloaded shape:", check.shape)
print(check.dtypes)
print(check.head())
assert check.shape[1] == 8, "Expected 8 columns"
assert check["order_date"].isna().sum() == 0, "Missing dates in clean file"
print(f"\nDone. Clean file saved to {CLEAN_PATH}")
