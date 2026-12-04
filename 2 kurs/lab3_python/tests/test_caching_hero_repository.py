"""Шаг 4: структурный паттерн Proxy изолирован от файловой системы."""
from unittest.mock import create_autospec

import pytest

from labs.lab3.storage.caching_hero_repository import CachingHeroRepository
from labs.lab3.storage.hero_repository import HeroRepository

pytestmark = pytest.mark.lab5


class TestCachingHeroRepository:
    def test_reads_storage_only_once(self, warrior_factory):
        storage = create_autospec(HeroRepository, instance=True)
        hero = warrior_factory()
        storage.find_all.return_value = [hero]
        cache = CachingHeroRepository(storage)
        assert storage.mock_calls == []  # До первого поиска чтения нет.

        first = cache.find_by_name("Артур")
        second = cache.find_by_name("Артур")

        assert first is hero
        assert second is first
        storage.find_all.assert_called_once_with()

    def test_caches_empty_storage(self):
        storage = create_autospec(HeroRepository, instance=True)
        storage.find_all.return_value = []
        cache = CachingHeroRepository(storage)
        assert cache.find_by_name("Никто") is None
        assert cache.find_by_name("Никто") is None
        assert cache.find_all() == []
        storage.find_all.assert_called_once_with()

    def test_saves_to_storage_and_updates_cache(self, warrior_factory):
        storage = create_autospec(HeroRepository, instance=True)
        old_hero = warrior_factory()
        storage.find_all.return_value = [old_hero]
        cache = CachingHeroRepository(storage)
        assert cache.find_by_name("Артур") is old_hero
        updated = warrior_factory()
        updated.add_gold(100)

        cache.save(updated)

        storage.save.assert_called_once_with(updated)
        assert storage.save.call_args.args[0] is updated
        assert cache.find_by_name("Артур") is updated
        storage.find_all.assert_called_once_with()
