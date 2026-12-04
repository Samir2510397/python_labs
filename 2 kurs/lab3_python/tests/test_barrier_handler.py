"""Шаг 2: классы эквивалентности, границы и состояние барьера."""
from unittest.mock import create_autospec

import pytest

from labs.lab3.defense.barrier_handler import BarrierHandler
from labs.lab3.defense.damage import Damage
from labs.lab3.defense.damage_handler import DamageHandler

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestBarrierHandler:
    @pytest.mark.parametrize("incoming, absorbed, remaining", [
        (0, 0, 0), (10, 10, 0), (29, 29, 0),
        (30, 30, 0), (31, 30, 1), (40, 30, 10),
    ])
    def test_handles_damage_boundaries(self, incoming, absorbed, remaining):
        # Arrange: ожидания получены из правила барьера, а не из его реализации.
        barrier = BarrierHandler(30)
        damage = Damage(incoming)

        # Act.
        barrier.handle(damage)

        # Assert.
        assert damage.absorbed == absorbed
        assert damage.amount == remaining
        assert damage.evaded is False

    def test_spends_capacity_across_hits(self):
        barrier = BarrierHandler(30)
        first, second, third = Damage(20), Damage(20), Damage(20)
        barrier.handle(first)
        barrier.handle(second)
        barrier.handle(third)
        assert (first.absorbed, first.amount) == (20, 0)
        assert (second.absorbed, second.amount) == (10, 10)
        assert (third.absorbed, third.amount) == (0, 20)

    def test_zero_damage_does_not_spend_capacity(self):
        barrier = BarrierHandler(30)
        barrier.handle(Damage(0))
        following = Damage(30)
        barrier.handle(following)
        assert (following.absorbed, following.amount) == (30, 0)

    def test_forwards_same_damage_to_next_handler(self):
        next_handler = create_autospec(DamageHandler, instance=True)
        barrier = BarrierHandler(30)
        barrier.set_next(next_handler)
        damage = Damage(40)
        barrier.handle(damage)
        next_handler.handle.assert_called_once_with(damage)
        assert next_handler.handle.call_args.args[0] is damage
        assert (damage.absorbed, damage.amount) == (30, 10)
