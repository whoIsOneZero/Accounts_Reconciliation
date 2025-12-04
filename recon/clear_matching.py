import pandas as pd

# -----------------------------
# CONFIG
# -----------------------------
INPUT_FILE = "AYEDUASE03_SORTED.xlsx"
OUTPUT_FILE = INPUT_FILE.replace('.xlsx', '_OUTPUT.xlsx')

# -----------------------------
# LOAD DATA
# -----------------------------
df = pd.read_excel(INPUT_FILE)
df.columns = [c.strip().upper() for c in df.columns]

# -----------------------------
# Identify pairs
# -----------------------------

# Mark rows to delete
delete_flags = [False] * len(df)

for i in range(len(df)):
    debit = df.loc[i, "DEBIT"]
    credit = df.loc[i, "CREDIT"]

    # Check row above
    if i > 0:
        prev_debit = df.loc[i-1, "DEBIT"]
        prev_credit = df.loc[i-1, "CREDIT"]

        # Debit-Credit match
        if pd.notna(debit) and debit == prev_credit:
            delete_flags[i] = True
            delete_flags[i-1] = True

        # Credit-Debit match
        if pd.notna(credit) and credit == prev_debit:
            delete_flags[i] = True
            delete_flags[i-1] = True

    # Check row below
    if i < len(df) - 1:
        next_debit = df.loc[i+1, "DEBIT"]
        next_credit = df.loc[i+1, "CREDIT"]

        if pd.notna(debit) and debit == next_credit:
            delete_flags[i] = True
            delete_flags[i+1] = True

        if pd.notna(credit) and credit == next_debit:
            delete_flags[i] = True
            delete_flags[i+1] = True

# -----------------------------
# Remove flagged rows
# -----------------------------
df_cleaned = df[~pd.Series(delete_flags)]

# -----------------------------
# SAVE RESULT
# -----------------------------
df_cleaned.to_excel(OUTPUT_FILE, index=False)

print("Done! Cleaned file saved to:", OUTPUT_FILE)
