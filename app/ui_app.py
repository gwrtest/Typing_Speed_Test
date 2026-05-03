# (main Tkinter window + event wiring)

import time
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from .modes import PassageMode, WordListMode
from .scores import ScoreManager, ScoreEntry


class TypingSpeedApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Typing Speed Test (OOP) — CPM + Word List Mode")
        self.minsize(940, 620)

        # timer state
        self.running = False
        self.start_time = None
        self.end_time = None

        # config
        self.duration = tk.IntVar(value=60)

        # scores
        self.scores = ScoreManager()

        # modes
        self.passage_mode = PassageMode()
        self.word_mode = WordListMode()
        self.modes = {
            "Passage": self.passage_mode,
            "Word List": self.word_mode
        }
        self.mode_name = tk.StringVar(value="Passage")
        self.mode = self.modes[self.mode_name.get()]

        # UI
        self._build_ui()

        # attach app widgets to modes (so modes can read/write widgets)
        for m in self.modes.values():
            m.attach_widgets(self)

        # initial sample + reset
        self._new_text()

    # ---------------- UI ----------------
    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self, padding=(14, 12))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text="Typing Speed Test", font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Timer starts on first keystroke. Track Raw/Corrected CPM and WPM.",
            font=("Segoe UI", 10)
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        controls = ttk.Frame(header)
        controls.grid(row=0, column=1, rowspan=2, sticky="e")

        ttk.Label(controls, text="Mode:").grid(row=0, column=0, padx=(0, 6), sticky="e")
        self.mode_combo = ttk.Combobox(controls, width=10, state="readonly", values=["Passage", "Word List"])
        self.mode_combo.set("Passage")
        self.mode_combo.grid(row=0, column=1, sticky="w")
        self.mode_combo.bind("<<ComboboxSelected>>", lambda e: self._switch_mode(self.mode_combo.get()))

        ttk.Label(controls, text="Duration:").grid(row=0, column=2, padx=(14, 6), sticky="e")
        duration_combo = ttk.Combobox(controls, width=8, state="readonly", values=[30, 60, 120, 300])
        duration_combo.set("60")
        duration_combo.grid(row=0, column=3, sticky="w")
        duration_combo.bind("<<ComboboxSelected>>", lambda e: self._set_duration(duration_combo.get()))

        ttk.Button(controls, text="Start / Restart", command=self.restart).grid(row=0, column=4, padx=(14, 0))
        ttk.Button(controls, text="New Text", command=self._new_text).grid(row=0, column=5, padx=(10, 0))
        ttk.Button(controls, text="High Scores", command=self._show_scores).grid(row=0, column=6, padx=(10, 0))

        main = ttk.Frame(self, padding=(14, 10))
        main.grid(row=1, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        ttk.Label(main, text="Prompt:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")

        self.prompt_box = tk.Text(
            main, height=6, wrap="word", font=("Consolas", 12),
            padx=10, pady=10, bg="#f7f7f7", relief="solid", borderwidth=1
        )
        self.prompt_box.grid(row=1, column=0, sticky="nsew", pady=(6, 12))
        self.prompt_box.configure(state="disabled")

        # Passage widgets
        self.passage_label = ttk.Label(main, text="Type here (passage mode):", font=("Segoe UI", 10, "bold"))
        self.passage_label.grid(row=2, column=0, sticky="w")

        self.passage_input = tk.Text(
            main, height=8, wrap="word", font=("Consolas", 12),
            padx=10, pady=10, relief="solid", borderwidth=1
        )
        self.passage_input.grid(row=3, column=0, sticky="nsew", pady=(6, 10))
        self.passage_input.bind("<KeyPress>", self._on_keypress_any)
        self.passage_input.bind("<KeyRelease>", lambda e: self._recompute_if_running())

        # Word list widgets
        self.word_frame = ttk.Frame(main)
        self.word_frame.grid(row=2, column=0, sticky="ew")
        self.word_frame.columnconfigure(1, weight=1)

        self.word_prompt_var = tk.StringVar(value="Next word: ")
        self.word_stats_var = tk.StringVar(value="Correct: 0  |  Attempted: 0")

        ttk.Label(self.word_frame, textvariable=self.word_prompt_var, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")

        self.word_entry = ttk.Entry(self.word_frame, font=("Consolas", 12))
        self.word_entry.grid(row=0, column=1, sticky="ew", padx=(10, 10))
        self.word_entry.bind("<KeyPress>", self._on_keypress_any)
        self.word_entry.bind("<space>", self._on_word_commit)
        self.word_entry.bind("<Return>", self._on_word_commit)

        ttk.Label(self.word_frame, textvariable=self.word_stats_var, font=("Segoe UI", 10)).grid(row=0, column=2, sticky="e")

        # Stats bar
        stats = ttk.Frame(main)
        stats.grid(row=4, column=0, sticky="ew")
        for i in range(7):
            stats.columnconfigure(i, weight=1)

        self.time_left_var = tk.StringVar(value="Time left: 60s")
        self.raw_cpm_var = tk.StringVar(value="Raw CPM: 0.0")
        self.corr_cpm_var = tk.StringVar(value="Corrected CPM: 0.0")
        self.wpm_var = tk.StringVar(value="WPM: 0.0")
        self.acc_var = tk.StringVar(value="Accuracy: 100.0%")
        self.err_var = tk.StringVar(value="Errors: 0")
        self.tip_var = tk.StringVar(value="Tip: Accuracy first; speed comes next.")

        ttk.Label(stats, textvariable=self.time_left_var).grid(row=0, column=0, sticky="w")
        ttk.Label(stats, textvariable=self.raw_cpm_var).grid(row=0, column=1, sticky="w")
        ttk.Label(stats, textvariable=self.corr_cpm_var).grid(row=0, column=2, sticky="w")
        ttk.Label(stats, textvariable=self.wpm_var).grid(row=0, column=3, sticky="w")
        ttk.Label(stats, textvariable=self.acc_var).grid(row=0, column=4, sticky="w")
        ttk.Label(stats, textvariable=self.err_var).grid(row=0, column=5, sticky="w")
        ttk.Label(stats, textvariable=self.tip_var).grid(row=0, column=6, sticky="e")

        footer = ttk.Frame(self, padding=(14, 8))
        footer.grid(row=2, column=0, sticky="ew")
        ttk.Label(
            footer,
            text="Scoring: raw CPM includes mistakes; corrected CPM counts only correct output; WPM = corrected CPM ÷ 5.",
            font=("Segoe UI", 9)
        ).grid(row=0, column=0, sticky="w")

    # ---------------- Mode switching ----------------
    def _switch_mode(self, new_mode: str):
        if self.running:
            self._finish(save=False)

        self.mode_name.set(new_mode)
        self.mode = self.modes[new_mode]
        self._new_text()

    def _set_duration(self, value: str):
        try:
            self.duration.set(int(value))
        except ValueError:
            self.duration.set(60)
        self._update_time_left(self.duration.get())

    # ---------------- New text / reset ----------------
    def _new_text(self):
        if self.mode_name.get() == "Passage":
            self.passage_mode.new_sample()
        else:
            self.word_mode.new_sample()

        self._set_prompt(self.mode.prompt_text())
        self.restart(clear_only=True)

    def restart(self, clear_only=False):
        self.running = False
        self.start_time = None
        self.end_time = None

        # show/hide widgets based on mode
        self.passage_mode.set_visible(self.mode_name.get() == "Passage")
        self.word_mode.set_visible(self.mode_name.get() == "Word List")

        # reset mode counters + inputs
        self.mode.reset()

        # reset stats
        self._update_time_left(self.duration.get())
        self._set_stats(0.0, 0.0, 0.0, 100.0, 0)
        if not clear_only:
            self.tip_var.set("Tip: Start typing — the timer begins on your first key.")

    def _set_prompt(self, text: str):
        self.prompt_box.configure(state="normal")
        self.prompt_box.delete("1.0", "end")
        self.prompt_box.insert("1.0", text)
        self.prompt_box.configure(state="disabled")

    # ---------------- Timer ----------------
    def _on_keypress_any(self, event):
        if not self.running:
            if event.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Caps_Lock"):
                return
            self.running = True
            self.start_time = time.perf_counter()
            self.end_time = self.start_time + self.duration.get()
            self.after(100, self._tick)

    def _tick(self):
        if not self.running:
            return

        now = time.perf_counter()
        remaining = max(0.0, self.end_time - now)
        self._update_time_left(int(remaining + 0.999))

        self._recompute_if_running()

        if remaining <= 0.0:
            self._finish(save=True)
            return

        self.after(100, self._tick)

    def _update_time_left(self, secs: int):
        self.time_left_var.set(f"Time left: {secs}s")

    # ---------------- Word commit ----------------
    def _on_word_commit(self, event=None):
        if self.mode_name.get() == "Word List":
            self.word_mode.commit_current_word()
            self._recompute_if_running()
        return "break"

    # ---------------- Scoring display ----------------
    def _recompute_if_running(self):
        if not self.running or self.start_time is None:
            return
        elapsed = max(1e-6, time.perf_counter() - self.start_time)
        minutes = elapsed / 60.0
        raw_cpm, corr_cpm, wpm, acc, errors, _typed_chars = self.mode.live_metrics(minutes)
        self._set_stats(raw_cpm, corr_cpm, wpm, acc, errors)
        self._coach_tip(acc, wpm)

    def _set_stats(self, raw_cpm, corr_cpm, wpm, acc, errors):
        self.raw_cpm_var.set(f"Raw CPM: {raw_cpm:.1f}")
        self.corr_cpm_var.set(f"Corrected CPM: {corr_cpm:.1f}")
        self.wpm_var.set(f"WPM: {wpm:.1f}")
        self.acc_var.set(f"Accuracy: {acc:.1f}%")
        self.err_var.set(f"Errors: {errors}")

    def _coach_tip(self, accuracy: float, wpm: float):
        if accuracy < 92:
            self.tip_var.set("Tip: Slow down slightly—accuracy boosts corrected CPM and WPM.")
        elif wpm < 40:
            self.tip_var.set("Tip: Aim for steady rhythm. Consistency beats bursts.")
        else:
            self.tip_var.set("Tip: Nice! Keep relaxed and read ahead by a word.")

    # ---------------- Finish + save score ----------------
    def _finish(self, save: bool):
        self.running = False
        self.mode.disable_input()

        duration_minutes = max(1e-6, self.duration.get()) / 60.0
        raw_cpm, corr_cpm, wpm, acc, errors, typed_chars = self.mode.final_metrics(duration_minutes)

        if save:
            entry = ScoreEntry(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                mode=self.mode_name.get(),
                duration_seconds=self.duration.get(),
                raw_cpm=float(f"{raw_cpm:.2f}"),
                corrected_cpm=float(f"{corr_cpm:.2f}"),
                wpm=float(f"{wpm:.2f}"),
                accuracy_pct=float(f"{acc:.2f}"),
                errors=int(errors),
                typed_chars=int(typed_chars),
                sample_preview=self.mode.sample_preview()
            )
            self.scores.save_entry(entry)

        messagebox.showinfo(
            "Results",
            f"Mode: {self.mode_name.get()}\n"
            f"Time: {self.duration.get()}s\n\n"
            f"Raw CPM: {raw_cpm:.1f}\n"
            f"Corrected CPM: {corr_cpm:.1f}\n"
            f"WPM (corrected CPM ÷ 5): {wpm:.1f}\n\n"
            f"Accuracy: {acc:.1f}%\n"
            f"Errors: {errors}\n"
        )

    def _show_scores(self):
        text = self.scores.format_top(limit=10)
        top = tk.Toplevel(self)
        top.title("High Scores")
        top.minsize(880, 340)
        t = tk.Text(top, wrap="none", font=("Consolas", 10))
        t.pack(fill="both", expand=True)
        t.insert("1.0", text)
        t.configure(state="disabled")