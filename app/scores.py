# (ScoreEntry + ScoreManager)

import json
import os
from dataclasses import dataclass, asdict

from .data import SCORE_FILE


@dataclass
class ScoreEntry:
    timestamp: str
    mode: str
    duration_seconds: int
    raw_cpm: float
    corrected_cpm: float
    wpm: float
    accuracy_pct: float
    errors: int
    typed_chars: int
    sample_preview: str


class ScoreManager:
    """Loads/saves/sorts score entries."""
    def __init__(self, path: str = SCORE_FILE, keep_top: int = 20):
        self.path = path
        self.keep_top = keep_top

    def load(self):
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def save_entry(self, entry: ScoreEntry):
        scores = self.load()
        scores.append(asdict(entry))

        # Highest WPM first, then accuracy
        scores.sort(key=lambda x: (x.get("wpm", 0), x.get("accuracy_pct", 0)), reverse=True)
        scores = scores[: self.keep_top]

        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2)

    def format_top(self, limit: int = 10) -> str:
        scores = self.load()
        if not scores:
            return "No scores yet. Complete a test to create your first high score!"

        lines = ["Top Scores (sorted by WPM)\n"]
        lines.append(
            f"{'Rank':<5}{'Mode':<10}{'WPM':>8}{'RawCPM':>9}{'CorrCPM':>10}{'Acc':>8}{'Dur':>6}   {'When':<19}"
        )
        lines.append("-" * 90)

        for i, s in enumerate(scores[:limit], start=1):
            lines.append(
                f"{i:<5}"
                f"{s.get('mode',''):<10}"
                f"{s.get('wpm', 0):>8.2f}"
                f"{s.get('raw_cpm', 0):>9.2f}"
                f"{s.get('corrected_cpm', 0):>10.2f}"
                f"{s.get('accuracy_pct', 0):>7.2f}%"
                f"{s.get('duration_seconds', 0):>6}s   "
                f"{s.get('timestamp', ''):<19}"
            )
        return "\n".join(lines)