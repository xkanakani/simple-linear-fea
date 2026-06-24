#!/usr/bin/env python3
"""Small desktop UI for Simple Linear FEA."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable, Dict, Optional

import simple_linear_fea as solver


BG = "#f6f8fa"
PANEL_BG = "#fbfdff"
TEXT = "#102a43"
MUTED = "#334e68"
BORDER = "#d8e4ef"
BLUE = "#e8f1ff"
GREEN = "#e8f7ef"
ORANGE = "#fff4df"
DISABLED_BG = "#edf2f7"
DISABLED_TEXT = "#829ab1"


class ColorButton(tk.Label):
    """Label-based button with explicit colors.

    Plain Tk Button colors can be ignored by macOS Aqua. A Label keeps the UI
    visible and close to the intended mock image.
    """

    def __init__(self, parent: tk.Widget, text: str, bg: str, command: Callable[[], None]) -> None:
        super().__init__(
            parent,
            text=text,
            bg=bg,
            fg=TEXT,
            activebackground=bg,
            activeforeground=TEXT,
            bd=1,
            relief=tk.SOLID,
            highlightthickness=0,
            padx=14,
            pady=6,
            cursor="hand2",
            font=("Helvetica", 10),
        )
        self.normal_bg = bg
        self.command = command
        self.enabled = True
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", self._hover)
        self.bind("<Leave>", self._leave)

    def _click(self, _event: tk.Event) -> None:
        if self.enabled:
            self.command()

    def _hover(self, _event: tk.Event) -> None:
        if self.enabled:
            self.configure(bg=self.normal_bg, fg=TEXT)

    def _leave(self, _event: tk.Event) -> None:
        if self.enabled:
            self.configure(bg=self.normal_bg, fg=TEXT)

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if enabled:
            self.configure(bg=self.normal_bg, fg=TEXT, cursor="hand2")
        else:
            self.configure(bg=DISABLED_BG, fg=DISABLED_TEXT, cursor="arrow")


class SimpleLinearFEAApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Simple Linear FEA")
        self.root.geometry("920x560")
        self.root.minsize(760, 460)
        self.root.configure(bg=BG)

        self.current_path = ""
        self.result_text = ""
        self.current_view = "Input"
        self.status_text = "Step 1: open a deck file, or load the included sample."
        self.view_contents: Dict[str, str] = {"Input": "", "Summary": "", "Result": ""}
        self.tab_labels: Dict[str, tk.Label] = {}
        self._updating_text = False

        self._build_widgets()
        self._show_welcome()
        self._select_view("Input")
        self.root.after_idle(self._force_initial_paint)

    def _build_widgets(self) -> None:
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill=tk.BOTH, expand=True, padx=20, pady=(14, 22))

        title = tk.Label(
            outer,
            text="Simple Linear FEA",
            bg=BG,
            fg=TEXT,
            anchor="w",
            font=("Helvetica", 20, "bold"),
        )
        title.pack(fill=tk.X)

        lead = tk.Label(
            outer,
            text="Open a card deck, run a 2D linear static analysis, then save the text result.",
            bg=BG,
            fg=MUTED,
            anchor="w",
            font=("Helvetica", 11),
        )
        lead.pack(fill=tk.X, pady=(2, 18))

        toolbar = tk.Frame(outer, bg=BG)
        toolbar.pack(fill=tk.X)

        self.open_button = ColorButton(toolbar, "Open Deck...", BLUE, self.open_deck)
        self.sample_button = ColorButton(toolbar, "Load Sample", GREEN, self.load_sample)
        self.run_button = ColorButton(toolbar, "Run Analysis", GREEN, self.run_analysis)
        self.save_button = ColorButton(toolbar, "Save Result...", ORANGE, self.save_result)
        for button in (self.open_button, self.sample_button, self.run_button, self.save_button):
            button.pack(side=tk.LEFT, padx=(0, 8))
        self.save_button.set_enabled(False)

        self.status_label = tk.Label(
            outer,
            text=self.status_text,
            bg=BG,
            fg=MUTED,
            anchor="w",
            font=("Helvetica", 10),
        )
        self.status_label.pack(fill=tk.X, pady=(10, 14))

        panel_border = tk.Frame(outer, bg=BORDER)
        panel_border.pack(fill=tk.BOTH, expand=True)

        panel = tk.Frame(panel_border, bg=PANEL_BG)
        panel.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        tab_bar = tk.Frame(panel, bg="#f2f7fb")
        tab_bar.pack(fill=tk.X)

        for view_name in ("Input", "Summary", "Result"):
            label = tk.Label(
                tab_bar,
                text=view_name,
                bg="#ffffff",
                fg=MUTED,
                bd=1,
                relief=tk.SOLID,
                padx=18,
                pady=6,
                cursor="hand2",
                font=("Helvetica", 10),
            )
            label.pack(side=tk.LEFT, padx=(6 if view_name == "Input" else 0, 5), pady=6)
            label.bind("<Button-1>", lambda _event, name=view_name: self._select_view(name))
            self.tab_labels[view_name] = label

        text_frame = tk.Frame(panel, bg=PANEL_BG)
        text_frame.pack(fill=tk.BOTH, expand=True)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        self.text_widget = tk.Text(
            text_frame,
            bg=PANEL_BG,
            fg=TEXT,
            insertbackground=TEXT,
            selectbackground="#bcd9ff",
            selectforeground=TEXT,
            wrap=tk.NONE,
            undo=False,
            bd=0,
            relief=tk.FLAT,
            highlightthickness=0,
            padx=18,
            pady=18,
            font=("Menlo", 11),
        )
        self.text_widget.tag_configure("body", foreground=TEXT, background=PANEL_BG)
        self.text_widget.grid(row=0, column=0, sticky="nsew")
        self.text_widget.bind("<<Modified>>", self._on_text_modified)
        self.text_widget.bind("<Key>", self._on_text_key)

        y_scroll = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text_widget.yview)
        x_scroll = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.text_widget.xview)
        self.text_widget.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

    def _force_initial_paint(self) -> None:
        self._select_view(self.current_view)
        self.root.update_idletasks()

    def _on_text_modified(self, _event: tk.Event) -> None:
        if self._updating_text:
            self.text_widget.edit_modified(False)
            return
        if self.current_view == "Input":
            self.view_contents["Input"] = self.text_widget.get("1.0", tk.END).rstrip("\n")
            self.result_text = ""
            self.view_contents["Result"] = "No result yet.\n\nRun an analysis after loading a deck file.\n"
            self.save_button.set_enabled(False)
        self.text_widget.edit_modified(False)

    def _on_text_key(self, event: tk.Event) -> Optional[str]:
        if self.current_view == "Input":
            return None
        if event.keysym in {"Left", "Right", "Up", "Down", "Prior", "Next", "Home", "End"}:
            return None
        return "break"

    def _write_text_widget(self, content: str) -> None:
        self._updating_text = True
        self.text_widget.configure(fg=TEXT, bg=PANEL_BG)
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", content, "body")
        self.text_widget.see("1.0")
        self.text_widget.edit_modified(False)
        self._updating_text = False

    def _refresh_tabs(self) -> None:
        for view_name, label in self.tab_labels.items():
            active = view_name == self.current_view
            label.configure(
                bg="#dbeafe" if active else "#ffffff",
                fg=TEXT if active else MUTED,
                font=("Helvetica", 10, "bold" if active else "normal"),
            )

    def _select_view(self, view_name: str) -> None:
        if self.current_view == "Input" and hasattr(self, "text_widget"):
            self.view_contents["Input"] = self.text_widget.get("1.0", tk.END).rstrip("\n")
        self.current_view = view_name
        self._refresh_tabs()
        self._write_text_widget(self.view_contents.get(view_name, ""))
        if view_name == "Input":
            self.text_widget.configure(insertwidth=2)
        else:
            self.text_widget.configure(insertwidth=0)

    def _set_view_content(self, view_name: str, content: str) -> None:
        self.view_contents[view_name] = content
        if self.current_view == view_name:
            self._write_text_widget(content)

    def _set_status(self, text: str) -> None:
        self.status_text = text
        self.status_label.configure(text=text, fg=MUTED, bg=BG)

    def _show_welcome(self) -> None:
        self._set_view_content(
            "Input",
            """Welcome to Simple Linear FEA
============================

How to use
----------
1. Click "Load Sample" to try the included 100-node cantilever example.
   Or click "Open Deck..." and select your own .deck/.dat/.txt file.

2. Click "Run Analysis".

3. Check the Result tab.

4. Click "Save Result..." to write the result text file.

Included sample
---------------
examples/cantilever_plate_100_nodes.deck
""",
        )
        self._set_view_content("Summary", "No model loaded yet.\n\nClick Load Sample or Open Deck... to begin.\n")
        self._set_view_content("Result", "No result yet.\n\nRun an analysis after loading a deck file.\n")
        self.current_view = "Input"

    def _sample_path(self) -> str:
        here = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(here, "examples", "cantilever_plate_100_nodes.deck"),
            os.path.join(os.path.dirname(here), "examples", "cantilever_plate_100_nodes.deck"),
            os.path.join(os.getcwd(), "examples", "cantilever_plate_100_nodes.deck"),
        ]
        for path in candidates:
            if os.path.exists(path):
                return path
        raise FileNotFoundError("Sample deck was not found.")

    def load_sample(self) -> None:
        try:
            self._load_deck_path(self._sample_path())
        except Exception as exc:
            messagebox.showerror("Sample load failed", str(exc))

    def open_deck(self) -> None:
        path = filedialog.askopenfilename(
            title="Open card deck",
            filetypes=[
                ("Deck files", "*.deck *.dat *.txt"),
                ("All files", "*"),
            ],
        )
        if path:
            self._load_deck_path(path)

    def _display_path(self, path: str) -> str:
        return os.path.basename(path) or path

    def _load_deck_path(self, path: str) -> None:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                content = handle.read()
            model = solver.read_deck(path)
            summary = solver.model_summary_text(model, input_path=self._display_path(path))
        except Exception as exc:
            self.current_path = ""
            messagebox.showerror("Open failed", str(exc))
            return

        self.current_path = path
        self.result_text = ""
        self._set_view_content("Input", content)
        self._set_view_content("Summary", summary)
        self._set_view_content("Result", "No result yet.\n\nClick Run Analysis to solve the loaded model.\n")
        self.save_button.set_enabled(False)
        self._set_status(f"Loaded {os.path.basename(path)}. Step 2: click Run Analysis.")
        self._select_view("Summary")

    def run_analysis(self) -> None:
        if not self.current_path:
            messagebox.showinfo("No file", "Open a card deck file first, or click Load Sample.")
            return

        try:
            model = solver.read_deck(self.current_path)
            result = solver.analyze(model)
            display_path = self._display_path(self.current_path)
            self.result_text = solver.result_to_text(result, input_path=display_path)
        except Exception as exc:
            messagebox.showerror("Analysis failed", str(exc))
            return

        self._set_view_content("Summary", solver.model_summary_text(result.model, input_path=self._display_path(self.current_path)))
        self._set_view_content("Result", self.result_text)
        self.save_button.set_enabled(True)
        self._set_status(
            f"Solved {len(result.model.nodes)} nodes / {len(result.model.elements)} elements. "
            "Step 3: save the result if needed."
        )
        self._select_view("Result")

    def save_result(self) -> None:
        if not self.result_text:
            messagebox.showinfo("No result", "Run the analysis first.")
            return

        base = os.path.splitext(os.path.basename(self.current_path))[0] if self.current_path else "result"
        path = filedialog.asksaveasfilename(
            title="Save result",
            initialfile=f"{base}.out.txt",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*")],
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self.result_text)
        except Exception as exc:
            messagebox.showerror("Save failed", str(exc))
            return

        self._set_status(f"Saved result to {os.path.basename(path)}")


def main() -> int:
    root = tk.Tk()
    SimpleLinearFEAApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
