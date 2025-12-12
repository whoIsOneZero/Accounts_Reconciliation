import os
import pandas as pd


class Reconciler:

    # ----------------------------------------------------
    # Clean debit/credit columns
    # ----------------------------------------------------
    @staticmethod
    def clean_numeric_column(df, col_name):
        """Convert column to numeric safely, removing commas and blanks."""
        if col_name in df.columns:
            df[col_name] = (
                df[col_name]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
                .replace({"": None})
            )
            df[col_name] = pd.to_numeric(df[col_name], errors="coerce")
        return df

    # ----------------------------------------------------
    # Add sort key from the larger of DEBIT/CREDIT
    # ----------------------------------------------------
    @staticmethod
    def add_sortkey(df):
        """Add SORTKEY column based on DEBIT/CREDIT max."""

        def safe_max(row):
            vals = [row.get("DEBIT"), row.get("CREDIT")]
            nums = [v for v in vals if pd.notna(v)]
            return max(nums) if nums else 0

        df["SORTKEY"] = df.apply(safe_max, axis=1)
        return df

    # ----------------------------------------------------
    # Identify matched debit-credit pairs
    # ----------------------------------------------------
    @staticmethod
    def identify_matched_pairs(df):
        """Mark rows that are matched debit-credit pairs."""
        delete_flags = [False] * len(df)
        matched_pairs = []

        for i in range(len(df)):
            debit = df.loc[i, "DEBIT"]
            credit = df.loc[i, "CREDIT"]

            # Check row above
            if i > 0:
                prev_debit = df.loc[i - 1, "DEBIT"]
                prev_credit = df.loc[i - 1, "CREDIT"]

                if pd.notna(debit) and debit == prev_credit:
                    delete_flags[i] = delete_flags[i - 1] = True
                    matched_pairs.append(df.loc[[i - 1, i]])

                if pd.notna(credit) and credit == prev_debit:
                    delete_flags[i] = delete_flags[i - 1] = True
                    matched_pairs.append(df.loc[[i - 1, i]])

            # Check row below
            if i < len(df) - 1:
                next_debit = df.loc[i + 1, "DEBIT"]
                next_credit = df.loc[i + 1, "CREDIT"]

                if pd.notna(debit) and debit == next_credit:
                    delete_flags[i] = delete_flags[i + 1] = True
                    matched_pairs.append(df.loc[[i, i + 1]])

                if pd.notna(credit) and credit == next_debit:
                    delete_flags[i] = delete_flags[i + 1] = True
                    matched_pairs.append(df.loc[[i, i + 1]])

        matched_df = pd.concat(matched_pairs).drop_duplicates(
        ) if matched_pairs else pd.DataFrame()
        cleaned_df = df[~pd.Series(delete_flags)].copy()

        return (
            cleaned_df.drop(columns=["SORTKEY"], errors="ignore"),
            matched_df.drop(columns=["SORTKEY"], errors="ignore"),
        )

    # ----------------------------------------------------
    # Process single CSV file
    # ----------------------------------------------------
    @staticmethod
    def process_csv(file_path, output_folder, log_callback=None):
        """Full processing pipeline for one CSV file."""
        if log_callback:
            log_callback(f"Processing: {file_path}")

        # Load and normalize column names
        df = pd.read_csv(file_path)
        df.columns = [c.strip().upper() for c in df.columns]

        # --------------------------------------------
        # Convert DATE from "DD.MM.YYYY" to datetime
        # --------------------------------------------
        if "DATE" in df.columns:
            df["DATE"] = (
                pd.to_datetime(df["DATE"], format="%d.%m.%Y", errors="coerce")
                .dt.date
            )

            # Remove footer rows & invalid date rows
            df = df[df["DATE"].notna()].copy()

        # Clean numeric columns
        for col in ["DEBIT", "CREDIT"]:
            df = Reconciler.clean_numeric_column(df, col)

        # Add sorting helper
        df = Reconciler.add_sortkey(df)

        # Preliminary sort by SORTKEY
        df = df.sort_values(
            by="SORTKEY", ascending=True).reset_index(drop=True)

        # Identify matched pairs
        cleaned_df, matched_df = Reconciler.identify_matched_pairs(df)

        # --------------------------------------------
        # Final chronological sorting by DATE
        # --------------------------------------------
        if "DATE" in cleaned_df.columns:
            cleaned_df = cleaned_df.sort_values(by="DATE", ascending=True)

        if "DATE" in matched_df.columns:
            matched_df = matched_df.sort_values(by="DATE", ascending=True)

        # --------------------------------------------
        # Export results
        # --------------------------------------------
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        out_file = os.path.join(output_folder, f"{base_name}_processed.xlsx")

        with pd.ExcelWriter(out_file, engine="openpyxl") as writer:
            cleaned_df.to_excel(writer, sheet_name="Cleaned", index=False)
            matched_df.to_excel(
                writer, sheet_name="Matched Pairs", index=False)

        if log_callback:
            log_callback(f"✔ Done → {out_file}\n")

        return out_file
