import os
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk

# -----------------------------
# RECONCILIATION LOGIC
# -----------------------------


class Reconciler:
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

    @staticmethod
    def add_sortkey(df):
        """Add SORTKEY column based on DEBIT/CREDIT max."""
        def safe_max(row):
            vals = [row.get("DEBIT"), row.get("CREDIT")]
            nums = [v for v in vals if pd.notna(v)]
            return max(nums) if nums else 0
        df["SORTKEY"] = df.apply(safe_max, axis=1)
        return df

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
        return cleaned_df.drop(columns=["SORTKEY"], errors="ignore"), matched_df.drop(columns=["SORTKEY"], errors="ignore")

    @staticmethod
    def process_csv(file_path, output_folder, log_callback=None):
        """Full processing pipeline for one CSV file."""
        if log_callback:
            log_callback(f"Processing: {file_path}")

        df = pd.read_csv(file_path)
        df.columns = [c.strip().upper() for c in df.columns]

        for col in ["DEBIT", "CREDIT"]:
            df = Reconciler.clean_numeric_column(df, col)

        df = Reconciler.add_sortkey(df)
        df = df.sort_values(
            by="SORTKEY", ascending=True).reset_index(drop=True)
        cleaned_df, matched_df = Reconciler.identify_matched_pairs(df)

        # Export
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        out_file = os.path.join(output_folder, f"{base_name}_processed.xlsx")
        with pd.ExcelWriter(out_file, engine="openpyxl") as writer:
            cleaned_df.to_excel(writer, sheet_name="Cleaned", index=False)
            matched_df.to_excel(
                writer, sheet_name="Matched Pairs", index=False)

        if log_callback:
            log_callback(f"✔ Done → {out_file}\n")
        return out_file

# -----------------------------
# GUI
# -----------------------------


class ReconMateApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ReconMate - CSV Reconciliation Tool")
        self.root.geometry("750x550")
        self.root.resizable(False, False)

        # State
        self.dark_mode = False

        # Frame
        self.frame = tk.Frame(root, padx=10, pady=10)
        self.frame.pack(fill=tk.BOTH, expand=True)

        # Input folder
        tk.Label(self.frame, text="Input Folder:").grid(
            row=0, column=0, sticky="w")
        self.input_entry = tk.Entry(self.frame, width=55)
        self.input_entry.grid(row=0, column=1, padx=5)
        tk.Button(self.frame, text="Browse", command=self.browse_input,
                  bg="#2196F3", fg="white").grid(row=0, column=2, padx=5)

        # Output folder
        tk.Label(self.frame, text="Output Folder:").grid(
            row=1, column=0, sticky="w")
        self.output_entry = tk.Entry(self.frame, width=55)
        self.output_entry.grid(row=1, column=1, padx=5)
        tk.Button(self.frame, text="Browse", command=self.browse_output,
                  bg="#2196F3", fg="white").grid(row=1, column=2, padx=5)

        # Run button
        self.run_btn = tk.Button(self.frame, text="Run Reconciliation",
                                 command=self.run_reconciliation, bg="#4CAF50", fg="white", width=25)
        self.run_btn.grid(row=2, column=1, pady=10)

        # Dark mode toggle
        self.dark_btn = tk.Button(self.frame, text="Toggle Dark Mode",
                                  command=self.toggle_dark_mode, bg="#9C27B0", fg="white", width=20)
        self.dark_btn.grid(row=2, column=2, pady=10)

        # Progress bar
        self.progress = ttk.Progressbar(
            self.frame, orient="horizontal", length=500, mode="determinate")
        self.progress.grid(row=3, column=0, columnspan=3, pady=10)

        # Log window
        self.log = scrolledtext.ScrolledText(self.frame, width=90, height=25)
        self.log.grid(row=4, column=0, columnspan=3, pady=10)

        # Apply default light theme
        self.apply_theme()

    # -----------------------------
    # GUI METHODS
    # -----------------------------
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

    def log_message(self, message):
        self.log.insert(tk.END, message + "\n")
        self.log.see(tk.END)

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

        self.progress["maximum"] = len(files)
        self.progress["value"] = 0
        self.log_message(f"Found {len(files)} CSV files.\n")

        for i, file in enumerate(files, start=1):
            Reconciler.process_csv(os.path.join(
                input_folder, file), output_folder, log_callback=self.log_message)
            self.progress["value"] = i
            self.root.update_idletasks()

        self.log_message("All files processed successfully!")
        messagebox.showinfo("Done", "Reconciliation completed!")

    def toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        self.apply_theme()

    def apply_theme(self):
        if self.dark_mode:
            bg_color = "#2E2E2E"
            fg_color = "#FFFFFF"
        else:
            bg_color = "#F5F5F5"
            fg_color = "#000000"

        self.frame.config(bg=bg_color)

        for widget in self.frame.winfo_children():
            if isinstance(widget, tk.Label):
                widget.config(bg=bg_color, fg=fg_color)
            elif isinstance(widget, tk.Entry):
                widget.config(bg=bg_color, fg=fg_color,
                              insertbackground=fg_color)
            elif isinstance(widget, scrolledtext.ScrolledText):
                widget.config(bg=bg_color, fg=fg_color,
                              insertbackground=fg_color)
            elif isinstance(widget, tk.Button):
                # Keep original button color, just update fg
                widget.config(fg="white")


# -----------------------------
# RUN APP
# -----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ReconMateApp(root)
    root.mainloop()
