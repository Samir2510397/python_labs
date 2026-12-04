"""Порождающий паттерн Singleton: все обращения возвращают один объект."""
import pytest

from labs.lab3.core.dice import Dice

pytestmark = pytest.mark.lab5


class TestDice:
    def test_returns_same_instance(self):
        first = Dice()
        second = Dice()
        assert first is second
