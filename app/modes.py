# (ModeBase, PassageMode, WordListMode)

import random
from typing import TYPE_CHECKING

from .data import PASSAGES, COMMON_WORDS

if TYPE_CHECKING:
    from .ui_app import TypingSpeedApp


class ModeBase:
    """Abstract-ish base class for modes."""
    name = "Base"

    def attach_widgets(self, app: "TypingSpeedApp"):
        self.app = app

    def reset(self):
        raise NotImplementedError

    def prompt_text(self) -> str:
        raise NotImplementedError

    def set_visible(self, visible: bool):
        raise NotImplementedError

    def disable_input(self):
        raise NotImplementedError

    def enable_input(self):
        raise NotImplementedError

    def typed_chars_count(self) -> int:
        raise NotImplementedError

    def live_metrics(self, elapsed_minutes: float):
        """
        Return:
        (raw_cpm, corrected_cpm, wpm, accuracy_pct, errors, typed_chars)
        """
        raise NotImplementedError

    def final_metrics(self, duration_minutes: float):
        return self.live_metrics(duration_minutes)

    def sample_preview(self) -> str:
        return ""


class PassageMode(ModeBase):
    name = "Passage"

    def __init__(self):
        self.target = ""
        self._cached_prompt = ""

    def new_sample(self):
        self.target = random.choice(PASSAGES)
        self._cached_prompt = self.target

    def reset(self):
        if not self.target:
            self.new_sample()
        self.app.passage_input.configure(state="normal")
        self.app.passage_input.delete("1.0", "end")
        self.app.passage_input.focus_set()

    def prompt_text(self) -> str:
        return self._cached_prompt

    def set_visible(self, visible: bool):
        if visible:
            self.app.word_frame.grid_remove()
            self.app.passage_label.grid()
            self.app.passage_input.grid()
        else:
            self.app.passage_label.grid_remove()
            self.app.passage_input.grid_remove()

    def disable_input(self):
        self.app.passage_input.configure(state="disabled")

    def enable_input(self):
        self.app.passage_input.configure(state="normal")

    def _typed_text(self) -> str:
        return self.app.passage_input.get("1.0", "end-1c")

    def _compare_chars(self, typed: str):
        correct = 0
        for i, ch in enumerate(typed):
            if i < len(self.target) and ch == self.target[i]:
                correct += 1
        errors = len(typed) - correct
        return correct, errors

    def typed_chars_count(self) -> int:
        return len(self._typed_text())

    def live_metrics(self, elapsed_minutes: float):
        typed = self._typed_text()
        typed_chars = len(typed)
        correct_chars, errors = self._compare_chars(typed)

        raw_cpm = typed_chars / elapsed_minutes if elapsed_minutes > 0 else 0.0
        corrected_cpm = correct_chars / elapsed_minutes if elapsed_minutes > 0 else 0.0

        wpm = corrected_cpm / 5.0
        accuracy = (correct_chars / typed_chars) * 100.0 if typed_chars > 0 else 100.0
        return raw_cpm, corrected_cpm, wpm, accuracy, errors, typed_chars

    def sample_preview(self) -> str:
        t = self.target
        return (t[:80] + "…") if len(t) > 80 else t


class WordListMode(ModeBase):
    name = "Word List"

    def __init__(self):
        self.words = []
        self.index = 0
        self.correct_words = 0
        self.attempted_words = 0
        self.raw_chars = 0
        self.corrected_chars = 0
        self.errors = 0
        self._cached_prompt = ""

    def new_sample(self):
        self.words = random.choices(COMMON_WORDS, k=200)
        self._cached_prompt = " ".join(self.words[:60]) + " …"

    def reset(self):
        if not self.words:
            self.new_sample()

        self.index = 0
        self.correct_words = 0
        self.attempted_words = 0
        self.raw_chars = 0
        self.corrected_chars = 0
        self.errors = 0

        self.app.word_entry.configure(state="normal")
        self.app.word_entry.delete(0, "end")
        self.app.word_entry.focus_set()
        self._update_word_prompt()

    def prompt_text(self) -> str:
        return self._cached_prompt

    def set_visible(self, visible: bool):
        if visible:
            self.app.passage_label.grid_remove()
            self.app.passage_input.grid_remove()
            self.app.word_frame.grid()
        else:
            self.app.word_frame.grid_remove()

    def disable_input(self):
        self.app.word_entry.configure(state="disabled")

    def enable_input(self):
        self.app.word_entry.configure(state="normal")

    def typed_chars_count(self) -> int:
        return self.raw_chars

    def expected_word(self):
        if self.index >= len(self.words):
            return ""
        return self.words[self.index]

    def commit_current_word(self):
        typed_word = self.app.word_entry.get().strip()
        self.app.word_entry.delete(0, "end")

        if not typed_word:
            return

        expected = self.expected_word()
        self.attempted_words += 1

        # Raw CPM includes all typed characters (including mistakes)
        self.raw_chars += len(typed_word) + 1  # + delimiter

        if typed_word == expected:
            self.correct_words += 1
            # Corrected CPM counts only correctly typed words (+ delimiter)
            self.corrected_chars += len(expected) + 1
        else:
            self.errors += 1

        self.index = min(self.index + 1, len(self.words))
        self._update_word_prompt()

    def _update_word_prompt(self):
        current = self.expected_word() if self.index < len(self.words) else "(done)"
        self.app.word_prompt_var.set(f"Next word: {current}")
        self.app.word_stats_var.set(f"Correct: {self.correct_words}  |  Attempted: {self.attempted_words}")

    def live_metrics(self, elapsed_minutes: float):
        raw_cpm = self.raw_chars / elapsed_minutes if elapsed_minutes > 0 else 0.0
        corrected_cpm = self.corrected_chars / elapsed_minutes if elapsed_minutes > 0 else 0.0
        wpm = corrected_cpm / 5.0

        accuracy = (self.correct_words / self.attempted_words) * 100.0 if self.attempted_words > 0 else 100.0
        return raw_cpm, corrected_cpm, wpm, accuracy, self.errors, self.raw_chars

    def sample_preview(self) -> str:
        return " ".join(self.words[:20]) + " …"