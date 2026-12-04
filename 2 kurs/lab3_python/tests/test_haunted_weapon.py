"""Дополнительное задание: адаптер делегирует удар оружию."""
from unittest.mock import create_autospec

import pytest

from labs.lab3.combat.hit import Hit
from labs.lab3.enemy.haunted_weapon import HauntedWeapon
from labs.lab3.item.weapon import Weapon

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestHauntedWeapon:
    def test_delegates_hit_to_weapon_without_losing_critical(self):
        weapon = create_autospec(Weapon, instance=True)
        weapon.damage = 14
        expected = Hit(28, True)
        weapon.roll_damage.return_value = expected
        enemy = HauntedWeapon(weapon)

        actual = enemy.roll_damage()

        assert actual is expected
        weapon.roll_damage.assert_called_once_with()

    def test_derives_enemy_stats_from_weapon(self):
        weapon = create_autospec(Weapon, instance=True)
        weapon.damage, weapon.price, weapon.name = 14, 90, "Эльфийский лук"
        enemy = HauntedWeapon(weapon)
        assert enemy.max_health == 70
        assert enemy.health == 70
        assert enemy.experience_reward == 45
        assert enemy.name == "Одержимый Эльфийский лук"
        assert enemy.code == "haunted-weapon"

    def test_adapter_owns_health_and_limits_it_to_zero(self):
        weapon = create_autospec(Weapon, instance=True)
        weapon.damage = 14
        enemy = HauntedWeapon(weapon)
        assert enemy.receive_hit(15).amount == 15
        assert enemy.health == 55
        enemy.receive_hit(100)
        assert enemy.health == 0
        assert not enemy.is_alive()
        assert weapon.mock_calls == []
