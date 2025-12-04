import pandas as pd

# ------------------------------
# CONFIG
# ------------------------------
INPUT_FILE = "input.xlsx"
OUTPUT_FILE = "sorted_output.xlsx"

# ------------------------------
# LOAD DATA
# ------------------------------
df = pd.read_excel(INPUT_FILE)

# Clean column names just in case
df.columns = [c.strip().upper() for c in df.columns]

# ------------------------------
# STEP 1: Create Group ID
# Every CREDIT starts a new group.
# Debits inherit the previous group's ID.
# ------------------------------
group_ids = []
current_group = None

for credit in df["CREDIT"]:
    if pd.notna(credit) and credit != 0:
        # Credit row → start new group
        current_group = len(group_ids) + 1
    group_ids.append(current_group)

df["GROUP_ID"] = group_ids

# ------------------------------
# STEP 2: Assign the group's CREDIT VALUE
# Used to sort groups by their main credit.
# ------------------------------
# Get the credit for each group
group_credit_map = df[df["CREDIT"].notna()][["GROUP_ID", "CREDIT"]] \
    .drop_duplicates() \
    .set_index("GROUP_ID")["CREDIT"] \
    .to_dict()

df["GROUP_CREDIT_VALUE"] = df["GROUP_ID"].map(group_credit_map)

# ------------------------------
# STEP 3: Sort by
# 1. Group Credit Amount (ascending)
# 2. Group ID (to keep groups intact)
# 3. Original Row Order (to preserve debit order)
# ------------------------------
df["ORIGINAL_ORDER"] = range(len(df))

df_sorted = df.sort_values(
    by=["GROUP_CREDIT_VALUE", "GROUP_ID", "ORIGINAL_ORDER"],
    ascending=[True, True, True]
)

# Drop helper column from final output if you want
df_sorted = df_sorted.drop(columns=["ORIGINAL_ORDER"])

# ------------------------------
# SAVE RESULT
# ------------------------------
df_sorted.to_excel(OUTPUT_FILE, index=False)

print("Sorting completed →", OUTPUT_FILE)
