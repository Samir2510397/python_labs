"""Быстрая проверка, что демонстрация собирает и запускает все подсистемы."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

pytestmark = [pytest.mark.lab5, pytest.mark.smoke]


class TestSmoke:
    def test_demo_runs_and_shows_all_patterns(self, tmp_path):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "labs.lab3.demo"],
            cwd=tmp_path, env={**os.environ, "PYTHONPATH": str(root)},
            text=True, encoding="utf-8", capture_output=True, timeout=15,
        )
        assert result.returncode == 0, result.stderr
        for name in ("Цепочка обязанностей", "Стратегия", "Декоратор", "Адаптер",
                     "Наблюдатель", "Заместитель", "Фасад"):
            assert f"===== {name} =====" in result.stdout
        assert not (tmp_path / "saves").exists()
