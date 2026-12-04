"""Шаг 4: структурный паттерн Proxy изолирован от файловой системы."""
from unittest.mock import create_autospec

import pytest

from labs.lab3.storage.caching_hero_repository import CachingHeroRepository
from labs.lab3.storage.hero_repository import HeroRepository

pytestmark = [pytest.mark.lab5, pytest.mark.unit]


class TestCachingHeroRepository:
    def test_loads_lazily(self):
        storage = create_autospec(HeroRepository, instance=True)
        CachingHeroRepository(storage)
        assert storage.mock_calls == []

    def test_reads_storage_only_once(self, warrior_factory):
        storage = create_autospec(HeroRepository, instance=True)
        hero = warrior_factory()
        storage.find_all.return_value = [hero]
        cache = CachingHeroRepository(storage)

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

    def test_find_all_returns_independent_list_with_cached_objects(self, warrior_factory):
        storage = create_autospec(HeroRepository, instance=True)
        hero = warrior_factory()
        storage.find_all.return_value = [hero]
        cache = CachingHeroRepository(storage)
        result = cache.find_all()
        assert result[0] is hero
        result.clear()
        assert cache.find_all() == [hero]
        storage.find_all.assert_called_once_with()

    def test_save_failure_does_not_replace_cached_hero(self, warrior_factory):
        storage = create_autospec(HeroRepository, instance=True)
        original, updated = warrior_factory(), warrior_factory()
        updated.add_gold(100)
        storage.find_all.return_value = [original]
        storage.save.side_effect = OSError("Хранилище недоступно")
        cache = CachingHeroRepository(storage)
        assert cache.find_by_name("Артур") is original

        with pytest.raises(OSError, match="Хранилище недоступно"):
            cache.save(updated)

        assert cache.find_by_name("Артур") is original
        storage.save.assert_called_once_with(updated)
