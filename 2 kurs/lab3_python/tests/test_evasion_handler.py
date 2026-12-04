"""Шаг 3: мок зависимости управляет исходом броска, обработчик настоящий."""
from unittest.mock import create_autospec, patch

import pytest

from labs.lab3.core.dice import Dice
from labs.lab3.defense.damage import Damage
from labs.lab3.defense.damage_handler import DamageHandler
from labs.lab3.defense.evasion_handler import EvasionHandler

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestEvasionHandler:
    def test_evades_and_stops_chain(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = True
        next_handler = create_autospec(DamageHandler, instance=True)
        handler = EvasionHandler(0.3)
        handler.set_next(next_handler)
        damage = Damage(40)

        # Меняем имя там, где обработчик его использует, а не в core.dice.
        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice) as singleton:
            handler.handle(damage)
            singleton.assert_called_once_with()

        assert damage.amount == 0
        assert damage.evaded is True
        assert damage.absorbed == 0
        dice.chance.assert_called_once_with(0.3)
        assert next_handler.mock_calls == []

    def test_forwards_damage_when_roll_fails(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = False
        next_handler = create_autospec(DamageHandler, instance=True)
        handler = EvasionHandler(0.3)
        handler.set_next(next_handler)
        damage = Damage(40)

        with patch("labs.lab3.defense.evasion_handler.Dice", return_value=dice) as singleton:
            handler.handle(damage)
            singleton.assert_called_once_with()

        assert damage.amount == 40
        assert damage.evaded is False
        dice.chance.assert_called_once_with(0.3)
        next_handler.handle.assert_called_once_with(damage)
        assert next_handler.handle.call_args.args[0] is damage
