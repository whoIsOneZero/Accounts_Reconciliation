import os
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

# -----------------------------
# FUNCTIONS
# -----------------------------


def process_file(file_path, output_folder, log_widget):
    log_widget.insert(tk.END, f"Processing: {file_path}\n")
    log_widget.see(tk.END)

    try:
        df = pd.read_csv(file_path)
        df.columns = [c.strip().upper() for c in df.columns]

        # Clean DEBIT / CREDIT columns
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

        # Safe SORTKEY
        def safe_max(row):
            vals = [row.get("DEBIT"), row.get("CREDIT")]
            nums = [v for v in vals if pd.notna(v)]
            return max(nums) if nums else 0

        df["SORTKEY"] = df.apply(safe_max, axis=1)
        df = df.sort_values(
            by="SORTKEY", ascending=True).reset_index(drop=True)

        # Identify matched debit-credit pairs
        delete_flags = [False] * len(df)
        matched_pairs = []

        for i in range(len(df)):
            debit = df.loc[i, "DEBIT"]
            credit = df.loc[i, "CREDIT"]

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

        matched_df = pd.concat(matched_pairs).drop_duplicates(
        ) if matched_pairs else pd.DataFrame()
        cleaned_df = df[~pd.Series(delete_flags)].copy()
        cleaned_df = cleaned_df.drop(columns=["SORTKEY"])
        matched_df = matched_df.drop(columns=["SORTKEY"], errors="ignore")

        # Export to Excel
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        out_file = os.path.join(output_folder, f"{base_name}_processed.xlsx")
        with pd.ExcelWriter(out_file, engine="openpyxl") as writer:
            cleaned_df.to_excel(writer, sheet_name="Cleaned", index=False)
            matched_df.to_excel(
                writer, sheet_name="Matched Pairs", index=False)

        log_widget.insert(tk.END, f"✔ Done → {out_file}\n\n")
        log_widget.see(tk.END)

    except Exception as e:
        log_widget.insert(tk.END, f"❌ Error processing {file_path}: {e}\n\n")
        log_widget.see(tk.END)

# -----------------------------
# GUI
# -----------------------------


class ReconMateApp:
    def __init__(self, root):
        self.root = root
        root.title("ReconMate - CSV Reconciliation Tool")
        root.geometry("700x500")
        root.resizable(False, False)

        # Style frame
        frame = tk.Frame(root, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Input folder
        tk.Label(frame, text="Input Folder:").grid(row=0, column=0, sticky="w")
        self.input_entry = tk.Entry(frame, width=50)
        self.input_entry.grid(row=0, column=1, padx=5)
        tk.Button(frame, text="Browse", command=self.browse_input).grid(
            row=0, column=2, padx=5)

        # Output folder
        tk.Label(frame, text="Output Folder:").grid(
            row=1, column=0, sticky="w")
        self.output_entry = tk.Entry(frame, width=50)
        self.output_entry.grid(row=1, column=1, padx=5)
        tk.Button(frame, text="Browse", command=self.browse_output).grid(
            row=1, column=2, padx=5)

        # Run button
        tk.Button(frame, text="Run Reconciliation", command=self.run_reconciliation,
                  bg="#4CAF50", fg="white", width=20).grid(row=2, column=1, pady=10)

        # Log window
        self.log = scrolledtext.ScrolledText(frame, width=80, height=20)
        self.log.grid(row=3, column=0, columnspan=3, pady=10)

    def browse_input(self):
        folder = filedialog.askdirectory()
        if folder:
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, folder)

    def browse_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, folder)

    def run_reconciliation(self):
        input_folder = self.input_entry.get()
        output_folder = self.output_entry.get()

        if not os.path.isdir(input_folder):
            messagebox.showerror("Error", "Input folder is invalid!")
            return
        if not os.path.isdir(output_folder):
            messagebox.showerror("Error", "Output folder is invalid!")
            return

        files = [f for f in os.listdir(
            input_folder) if f.lower().endswith(".csv")]
        if not files:
            messagebox.showinfo(
                "Info", "No CSV files found in the input folder.")
            return

        self.log.insert(tk.END, f"Found {len(files)} CSV files.\n\n")
        self.log.see(tk.END)

        for file in files:
            process_file(os.path.join(input_folder, file),
                         output_folder, self.log)

        self.log.insert(tk.END, "All files processed successfully!\n")
        self.log.see(tk.END)
        messagebox.showinfo("Done", "Reconciliation completed!")


# -----------------------------
# RUN APP
# -----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ReconMateApp(root)
    root.mainloop()
