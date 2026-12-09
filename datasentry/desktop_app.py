"""Tkinter desktop shell for DataSentry (Windows-first; runs on any platform with Tk)."""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from datasentry.profiler import DataProfiler
from datasentry.report_generator import generate_reports

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPORT_DIR = REPO_ROOT / "reports"


class DataSentryApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("DataSentry — Data Profiling")
        self.geometry("900x640")
        self.minsize(720, 520)

        self.profiler = DataProfiler()
        self.report_dir = tk.StringVar(value=str(DEFAULT_REPORT_DIR))
        self.selected_files: list[Path] = []
        self.monitor_paths: list[Path] = []
        self._worker: threading.Thread | None = None
        self._last_report_paths: dict[str, Path] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 4}
        frm = ttk.Frame(self, padding=8)
        frm.pack(fill=tk.BOTH, expand=True)

        files_row = ttk.LabelFrame(frm, text="Datasets")
        files_row.pack(fill=tk.X, **pad)
        ttk.Button(files_row, text="Select CSV / Parquet files…", command=self._pick_files).pack(
            side=tk.LEFT,
            padx=4,
            pady=4,
        )
        ttk.Button(files_row, text="Clear", command=self._clear_files).pack(side=tk.LEFT, padx=4)
        self.files_label = ttk.Label(files_row, text="No files selected")
        self.files_label.pack(side=tk.LEFT, padx=8)

        monitor_row = ttk.LabelFrame(frm, text="Folder monitoring (coming soon)")
        monitor_row.pack(fill=tk.X, **pad)
        ttk.Button(
            monitor_row,
            text="Select folders…",
            command=self._pick_folders,
            state=tk.DISABLED,
        ).pack(side=tk.LEFT, padx=4, pady=4)
        self.monitor_label = ttk.Label(monitor_row, text="Automatic monitoring ships in milestone 2")
        self.monitor_label.pack(side=tk.LEFT, padx=8)

        out_row = ttk.Frame(frm)
        out_row.pack(fill=tk.X, **pad)
        ttk.Label(out_row, text="Report output:").pack(side=tk.LEFT)
        ttk.Entry(out_row, textvariable=self.report_dir, width=60).pack(side=tk.LEFT, padx=4)
        ttk.Button(out_row, text="Browse…", command=self._pick_report_dir).pack(side=tk.LEFT)

        ctrl = ttk.Frame(frm)
        ctrl.pack(fill=tk.X, **pad)
        self.start_btn = ttk.Button(ctrl, text="Start profiling", command=self._start_profiling)
        self.start_btn.pack(side=tk.LEFT, padx=4)
        self.stop_btn = ttk.Button(ctrl, text="Stop", command=self._stop_profiling, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl, text="Open reports folder", command=self._open_reports).pack(
            side=tk.LEFT,
            padx=4,
        )

        self.summary = scrolledtext.ScrolledText(frm, height=10, state=tk.DISABLED)
        self.summary.pack(fill=tk.BOTH, expand=False, **pad)

        log_frame = ttk.LabelFrame(frm, text="Logs")
        log_frame.pack(fill=tk.BOTH, expand=True, **pad)
        self.log_view = scrolledtext.ScrolledText(log_frame, height=12, state=tk.DISABLED)
        self.log_view.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(frm, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W).pack(
            fill=tk.X,
            **pad,
        )

    def _pick_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select datasets",
            filetypes=[("Data files", "*.csv *.parquet"), ("All files", "*.*")],
        )
        if paths:
            self.selected_files = [Path(p) for p in paths]
            self.files_label.config(text=f"{len(self.selected_files)} file(s) selected")
            self._log(f"Selected {len(self.selected_files)} file(s).")

    def _clear_files(self) -> None:
        self.selected_files = []
        self.files_label.config(text="No files selected")

    def _pick_folders(self) -> None:
        folder = filedialog.askdirectory(title="Select folder to monitor")
        if folder:
            self.monitor_paths.append(Path(folder))
            self.monitor_label.config(text=", ".join(str(p) for p in self.monitor_paths))

    def _pick_report_dir(self) -> None:
        folder = filedialog.askdirectory(title="Report output folder")
        if folder:
            self.report_dir.set(folder)

    def _start_profiling(self) -> None:
        if not self.selected_files:
            messagebox.showwarning("No files", "Select at least one CSV or Parquet file.")
            return
        if self._worker and self._worker.is_alive():
            return
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("Profiling…")
        self._worker = threading.Thread(target=self._run_profiling, daemon=True)
        self._worker.start()

    def _stop_profiling(self) -> None:
        self.status_var.set("Stop requested (finishing current file)…")
        # Cooperative stop: full cancellation is added with folder monitor / job queue.

    def _run_profiling(self) -> None:
        try:
            out_dir = Path(self.report_dir.get())
            for path in self.selected_files:
                self._log(f"Profiling {path}…")
                result = self.profiler.profile_file(path)
                paths = generate_reports(result, out_dir)
                self._last_report_paths = paths
                summary = (
                    f"File: {path.name}\n"
                    f"Rows: {result.schema.row_count:,} | Columns: {len(result.schema.columns)}\n"
                    f"Duplicates: {result.duplicates.duplicate_rows:,} "
                    f"({result.duplicates.duplicate_pct}%)\n"
                    f"Quality: {'PASS' if result.quality.passed else 'ISSUES'}\n"
                    f"Reports: {', '.join(str(p.name) for p in paths.values())}\n"
                )
                self._set_summary(summary)
                self._log(f"Done {path.name}")
            self.status_var.set("Complete")
        except Exception as exc:  # noqa: BLE001 — surface errors in the desktop UI
            logger.exception("Profiling failed")
            self._log(f"ERROR: {exc}")
            self.status_var.set("Failed")
            messagebox.showerror("Profiling failed", str(exc))
        finally:
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)

    def _open_reports(self) -> None:
        out = Path(self.report_dir.get())
        out.mkdir(parents=True, exist_ok=True)
        if self._last_report_paths:
            path = next(iter(self._last_report_paths.values()))
            messagebox.showinfo("Reports", f"Latest report:\n{path}")
        else:
            messagebox.showinfo("Reports", f"Output folder:\n{out}")

    def _log(self, message: str) -> None:
        self.log_view.config(state=tk.NORMAL)
        self.log_view.insert(tk.END, message + "\n")
        self.log_view.see(tk.END)
        self.log_view.config(state=tk.DISABLED)

    def _set_summary(self, text: str) -> None:
        self.summary.config(state=tk.NORMAL)
        self.summary.delete("1.0", tk.END)
        self.summary.insert(tk.END, text)
        self.summary.config(state=tk.DISABLED)

    def destroy(self) -> None:
        self.profiler.close()
        super().destroy()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = DataSentryApp()
    app.mainloop()


if __name__ == "__main__":
    main()