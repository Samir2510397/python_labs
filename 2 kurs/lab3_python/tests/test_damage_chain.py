"""Поведенческий паттерн: прохождение цепочки, её остановка и запас барьера."""
from unittest.mock import create_autospec, patch

import pytest

from labs.lab3.core.dice import Dice
from labs.lab3.defense.armor_handler import ArmorHandler
from labs.lab3.defense.barrier_handler import BarrierHandler
from labs.lab3.defense.damage import Damage
from labs.lab3.defense.damage_handler import DamageHandler
from labs.lab3.defense.evasion_handler import EvasionHandler

pytestmark = pytest.mark.lab5


class TestDamageChain:
    def test_damage_passes_through_all_handlers_in_order(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = False
        chain = EvasionHandler(0.15)
        chain.set_next(ArmorHandler(0.3)).set_next(BarrierHandler(30))
        damage = Damage(50)

        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice):
            chain.handle(damage)

        dice.chance.assert_called_once_with(0.15)
        # 50 -> уклонения нет -> броня оставляет 35 -> барьер оставляет 5.
        assert (damage.amount, damage.absorbed, damage.evaded) == (5, 30, False)

    def test_evasion_stops_chain(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = True
        next_handler = create_autospec(DamageHandler, instance=True)
        handler = EvasionHandler(0.15)
        handler.set_next(next_handler)
        damage = Damage(50)

        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice):
            handler.handle(damage)

        assert (damage.amount, damage.evaded) == (0, True)
        dice.chance.assert_called_once_with(0.15)
        next_handler.handle.assert_not_called()

    def test_barrier_spends_capacity_across_hits(self):
        barrier = BarrierHandler(30)
        first, second, third = Damage(20), Damage(20), Damage(20)

        barrier.handle(first)
        barrier.handle(second)
        barrier.handle(third)

        assert (first.absorbed, first.amount) == (20, 0)
        assert (second.absorbed, second.amount) == (10, 10)
        assert (third.absorbed, third.amount) == (0, 20)
