import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from reconciler import Reconciler


class ReconMateApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ReconMate - CSV Reconciliation Tool")
        self.root.geometry("750x550")
        self.root.resizable(False, False)

        self.dark_mode = False
        self.frame = tk.Frame(root, padx=10, pady=10)
        self.frame.pack(fill=tk.BOTH, expand=True)

        self.create_widgets()
        self.apply_theme()

    def create_widgets(self):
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
        bg_color = "#2E2E2E" if self.dark_mode else "#F5F5F5"
        fg_color = "#FFFFFF" if self.dark_mode else "#000000"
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
                widget.config(fg="white")
