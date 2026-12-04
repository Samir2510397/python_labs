"""Общие данные для тестов №5; проверяемые объекты всегда настоящие."""
import pytest

from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import create_default_catalog


@pytest.fixture
def warrior_factory():
    """Каждый вызов создаёт независимого героя с обычным стартовым набором."""
    def create(name="Артур"):
        catalog = create_default_catalog()
        return (Hero.Builder().set_name(name).set_hero_class(HeroClass.WARRIOR)
                .set_starter_kit(HeroClass.WARRIOR.starter_kit(catalog)).build())
    return create
