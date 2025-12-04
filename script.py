import pandas as pd
import re


def extract_customer_and_date(details):
    date_pattern = r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})'
    date_match = re.search(date_pattern, details)
    date_found = date_match.group(1) if date_match else None
    customer_name = details.split()[0] if isinstance(details, str) else None
    return customer_name, date_found


def mark_reversals(df):
    df['cust'], df['ref_date'] = zip(
        *df['DETAILS'].astype(str).apply(extract_customer_and_date))

    lookup = {}
    for _, row in df.iterrows():
        if row['CREDIT'] > 0:      # Now CREDIT is numeric
            key = (row['cust'], row['ref_date'])
            lookup[key] = row['CREDIT']

    def is_reversal(row):
        if row['DEBIT'] <= 0:
            return False
        key = (row['cust'], row['ref_date'])
        return key in lookup and row['DEBIT'] == lookup[key]

    df['IS_REVERSAL'] = df.apply(is_reversal, axis=1)
    return df


# -------- MAIN SCRIPT -------- #

df = pd.read_csv("Ayeduase.csv", sep=",", engine="python")
df.columns = df.columns.str.strip()

print("Columns found:", list(df.columns))

# CLEAN NUMERIC FIELDS
for col in ["DEBIT", "CREDIT", "BALANCE"]:
    df[col] = (
        df[col]
        .astype(str)
        .str.replace(",", "")
        .replace("", "0")
        .astype(float)
    )

df = mark_reversals(df)
df_sorted = df.sort_values(by="IS_REVERSAL", ascending=False)
df_sorted.to_csv("sorted_output.csv", index=False)

print("\nFinished. Output saved as sorted_output.csv\n")
print(df_sorted)
