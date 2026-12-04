"""Шаг 1 практики: порождающий паттерн Singleton и контракт кубика."""
import pytest

from labs.lab3.core.dice import Dice

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestDice:
    @pytest.fixture(autouse=True)
    def reset_dice(self):
        # Singleton хранит общее состояние: каждый тест получает известный seed.
        Dice().reseed(2026)

    def test_returns_same_instance(self):
        first = Dice()
        second = Dice()
        assert first is second

    @pytest.mark.parametrize("low, high", [(1, 6), (-6, -1), (-3, 3)])
    def test_rolls_stay_within_bounds(self, low, high):
        for _ in range(100):
            result = Dice().roll(low, high)
            assert low <= result <= high

    def test_equal_bounds_return_only_value(self):
        assert Dice().roll(7, 7) == 7

    @pytest.mark.parametrize("probability, expected", [(0.0, False), (1.0, True)])
    def test_handles_certain_outcomes(self, probability, expected):
        for _ in range(100):
            assert Dice().chance(probability) is expected

    def test_picks_only_element(self):
        element = object()
        assert Dice().pick([element]) is element

    def test_picks_element_from_list(self):
        options = ["меч", "щит", "посох"]
        for _ in range(100):
            assert Dice().pick(options) in options

    def test_reseed_repeats_sequence(self):
        seed, count = 42, 10
        Dice().reseed(seed)
        first = [Dice().roll(1, 100) for _ in range(count)]
        Dice().reseed(seed)
        repeated = [Dice().roll(1, 100) for _ in range(count)]
        assert first == repeated

    def test_next_seed_stays_within_documented_range(self):
        for _ in range(100):
            assert 0 <= Dice().next_seed() < 1_000_000
