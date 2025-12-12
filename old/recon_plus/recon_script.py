import os
import pandas as pd

# ------------------------------------------------------
# CONFIG
# ------------------------------------------------------
INPUT_FOLDER = "inputs"         # Folder containing your CSV files
OUTPUT_FOLDER = "outputs"       # Where final Excel files will be saved

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ------------------------------------------------------
# FUNCTION TO PROCESS ONE FILE
# ------------------------------------------------------


def process_file(file_path):
    print(f"Processing: {file_path}")

    # Load CSV
    df = pd.read_csv(file_path)

    # Standardize column names
    df.columns = [c.strip().upper() for c in df.columns]

    # ------------------------------------------------------
    # CLEAN + CONVERT DEBIT / CREDIT TO NUMERIC
    # ------------------------------------------------------
    for col in ["DEBIT", "CREDIT"]:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
                .replace({"": None})
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # ------------------------------------------------------
    # 1. ADD SORTKEY SAFELY
    # ------------------------------------------------------
    def safe_max(row):
        vals = [row.get("DEBIT"), row.get("CREDIT")]
        nums = [v for v in vals if pd.notna(v)]
        return max(nums) if nums else 0

    df["SORTKEY"] = df.apply(safe_max, axis=1)

    # ------------------------------------------------------
    # 2. SORT USING SORTKEY
    # ------------------------------------------------------
    df = df.sort_values(by="SORTKEY", ascending=True).reset_index(drop=True)

    # ------------------------------------------------------
    # 3. IDENTIFY MATCHED DEBIT–CREDIT PAIRS
    # ------------------------------------------------------
    delete_flags = [False] * len(df)
    matched_pairs = []

    for i in range(len(df)):
        debit = df.loc[i, "DEBIT"]
        credit = df.loc[i, "CREDIT"]

        # Check row above
        if i > 0:
            prev_debit = df.loc[i-1, "DEBIT"]
            prev_credit = df.loc[i-1, "CREDIT"]

            if pd.notna(debit) and debit == prev_credit:
                delete_flags[i] = True
                delete_flags[i-1] = True
                matched_pairs.append(df.loc[[i-1, i]])

            if pd.notna(credit) and credit == prev_debit:
                delete_flags[i] = True
                delete_flags[i-1] = True
                matched_pairs.append(df.loc[[i-1, i]])

        # Check row below
        if i < len(df) - 1:
            next_debit = df.loc[i+1, "DEBIT"]
            next_credit = df.loc[i+1, "CREDIT"]

            if pd.notna(debit) and debit == next_credit:
                delete_flags[i] = True
                delete_flags[i+1] = True
                matched_pairs.append(df.loc[[i, i+1]])

            if pd.notna(credit) and credit == next_debit:
                delete_flags[i] = True
                delete_flags[i+1] = True
                matched_pairs.append(df.loc[[i, i+1]])

    # ------------------------------------------------------
    # 4. SPLIT INTO CLEANED AND REMOVED PAIRS
    # ------------------------------------------------------
    matched_df = pd.concat(matched_pairs).drop_duplicates(
    ) if matched_pairs else pd.DataFrame()
    cleaned_df = df[~pd.Series(delete_flags)].copy()

    # Remove SORTKEY column
    cleaned_df = cleaned_df.drop(columns=["SORTKEY"])
    matched_df = matched_df.drop(columns=["SORTKEY"], errors="ignore")

    # ------------------------------------------------------
    # 5. EXPORT RESULTS
    # ------------------------------------------------------
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    out_file = os.path.join(OUTPUT_FOLDER, f"{base_name}_processed.xlsx")

    with pd.ExcelWriter(out_file, engine="openpyxl") as writer:
        cleaned_df.to_excel(writer, sheet_name="Cleaned", index=False)
        matched_df.to_excel(writer, sheet_name="Matched Pairs", index=False)

    print(f"✔ Done → {out_file}\n")


# ------------------------------------------------------
# PROCESS ALL CSV FILES IN THE INPUT FOLDER
# ------------------------------------------------------
files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(".csv")]

if not files:
    print("No CSV files found in the 'inputs' folder.")
else:
    for file in files:
        process_file(os.path.join(INPUT_FOLDER, file))

print("All files processed successfully.")
