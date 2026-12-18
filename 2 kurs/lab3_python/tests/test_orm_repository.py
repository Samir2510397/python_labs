from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import create_default_catalog
from labs.lab6.entity.database import open_database
from labs.lab6.entity.repository import SqlAlchemyHeroRepository


def test_saves_hero_with_equipment():
    engine = open_database("sqlite://", echo=False)
    try:
        catalog = create_default_catalog()
        repository = SqlAlchemyHeroRepository(engine, catalog)
        mage = HeroClass.MAGE
        hero = (Hero.Builder().set_name("Лина").set_hero_class(mage)
                .set_starter_kit(mage.starter_kit(catalog)).set_gold(17).build())
        repository.save(hero)
        loaded = repository.find_by_name("Лина")

        assert loaded is not None
        assert loaded.gold == 17
        assert loaded.weapon.code == "apprentice-staff"
        assert loaded.armor.code == "linen-robe"
        assert len(repository.find_all()) == 1
    finally:
        engine.dispose()
