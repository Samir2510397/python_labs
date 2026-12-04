"""Полнота паттерна: запрос проходит все реальные звенья в нужном порядке."""
from unittest.mock import create_autospec, patch

import pytest

from labs.lab3.core.dice import Dice
from labs.lab3.defense.armor_handler import ArmorHandler
from labs.lab3.defense.barrier_handler import BarrierHandler
from labs.lab3.defense.damage import Damage
from labs.lab3.defense.evasion_handler import EvasionHandler

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestDamageChain:
    def test_damage_passes_through_all_handlers_in_order(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = False
        evasion, armor, barrier = EvasionHandler(0.15), ArmorHandler(0.3), BarrierHandler(30)
        evasion.set_next(armor).set_next(barrier)
        damage = Damage(50)

        # wraps записывает вызовы и исполняет настоящую логику звеньев.
        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice), \
                patch.object(armor, "handle", wraps=armor.handle) as armor_spy, \
                patch.object(barrier, "handle", wraps=barrier.handle) as barrier_spy:
            evasion.handle(damage)

        dice.chance.assert_called_once_with(0.15)
        armor_spy.assert_called_once_with(damage)
        barrier_spy.assert_called_once_with(damage)
        assert armor_spy.call_args.args[0] is damage
        assert barrier_spy.call_args.args[0] is damage
        # 50 -> броня оставляет 35 -> барьер поглощает 30 -> проходит 5.
        # При обратном порядке барьера и брони прошло бы 14.
        assert (damage.amount, damage.absorbed, damage.evaded) == (5, 30, False)

    def test_evasion_preserves_barrier_for_next_hit(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.side_effect = [True, False]
        chain = EvasionHandler(0.15)
        chain.set_next(ArmorHandler(0.3)).set_next(BarrierHandler(30))
        missed, following = Damage(50), Damage(50)

        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice):
            chain.handle(missed)
            chain.handle(following)

        assert (missed.amount, missed.absorbed, missed.evaded) == (0, 0, True)
        assert (following.amount, following.absorbed) == (5, 30)
