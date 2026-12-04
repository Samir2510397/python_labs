"""Шаг 5: интеграция настоящего репозитория, JSON, каталога и файлов."""
import json

import pytest

from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import IRON_SWORD, create_default_catalog
from labs.lab3.item.enchantment import FIERY, WARDING
from labs.lab3.progress.achievement import Achievement
from labs.lab3.storage.file_hero_repository import FileHeroRepository

pytestmark = [pytest.mark.lab5, pytest.mark.integration]


class TestFileHeroRepository:
    def test_restores_hero_through_new_repository(self, tmp_path):
        catalog = create_default_catalog()
        file = tmp_path / "heroes.json"
        writer = FileHeroRepository(file, catalog)
        original = (Hero.Builder().set_name("Артур").set_hero_class(HeroClass.WARRIOR)
                    .set_starter_kit(HeroClass.WARRIOR.starter_kit(catalog))
                    .set_level(2).set_experience(35).set_gold(175)
                    .set_achievements([Achievement.FIRST_BLOOD]).build())

        writer.save(original)
        reader = FileHeroRepository(file, create_default_catalog())
        restored = reader.find_by_name("Артур")

        assert restored is not None
        assert restored is not original
        assert restored.name == "Артур"
        assert restored.hero_class == HeroClass.WARRIOR
        assert (restored.level, restored.experience, restored.gold) == (2, 35, 175)
        assert restored.weapon.code == original.weapon.code
        assert restored.armor.code == original.armor.code
        assert restored.achievements == (Achievement.FIRST_BLOOD,)

    def test_missing_file_means_empty_storage(self, tmp_path):
        file = tmp_path / "missing.json"
        repository = FileHeroRepository(file, create_default_catalog())
        assert repository.find_all() == []
        assert repository.find_by_name("Артур") is None
        assert not file.exists()

    def test_restores_enchanted_equipment_and_inventory(self, tmp_path, warrior_factory):
        file = tmp_path / "nested" / "heroes.json"
        catalog = create_default_catalog()
        original = warrior_factory()
        original.weapon.enchant(FIERY)
        original.armor.enchant(WARDING)
        loot = catalog.create_weapon(IRON_SWORD)
        loot.enchant(FIERY)
        original.add_item(loot)

        FileHeroRepository(file, catalog).save(original)
        restored = FileHeroRepository(file, create_default_catalog()).find_by_name("Артур")

        assert restored.weapon.enchantments == (FIERY,)
        assert restored.armor.enchantments == (WARDING,)
        assert len(restored.inventory) == 1
        assert restored.inventory[0].code == IRON_SWORD
        assert restored.inventory[0].enchantments == (FIERY,)
        assert restored.inventory[0] is not loot
        assert restored.weapon.damage == original.weapon.damage
        assert restored.armor.defense == original.armor.defense

    def test_update_preserves_other_saved_heroes(self, tmp_path, warrior_factory):
        file = tmp_path / "heroes.json"
        writer = FileHeroRepository(file, create_default_catalog())
        arthur, merlin = warrior_factory("Артур"), warrior_factory("Мерлин")
        writer.save(arthur)
        writer.save(merlin)
        arthur.add_gold(100)
        writer.save(arthur)

        reader = FileHeroRepository(file, create_default_catalog())
        assert len(reader.find_all()) == 2
        assert reader.find_by_name("Артур").gold == 150
        assert reader.find_by_name("Мерлин").gold == 50

    def test_corrupt_json_is_not_silently_overwritten(self, tmp_path, warrior_factory):
        file = tmp_path / "heroes.json"
        broken = "{broken JSON"
        file.write_text(broken, encoding="utf-8")
        repository = FileHeroRepository(file, create_default_catalog())
        with pytest.raises(json.JSONDecodeError):
            repository.save(warrior_factory())
        assert file.read_text(encoding="utf-8") == broken
