"""Проверки поведения семи паттернов и их совместной работы в игре."""
import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from labs.lab3.combat.battle import Battle
from labs.lab3.combat.event_type import EventType
from labs.lab3.combat.hit import Hit
from labs.lab3.combat.outcome import Outcome
from labs.lab3.core.dice import Dice
from labs.lab3.core.unknown_code_error import UnknownCodeError
from labs.lab3.defense.armor_handler import ArmorHandler
from labs.lab3.defense.barrier_handler import BarrierHandler
from labs.lab3.defense.damage import Damage
from labs.lab3.defense.evasion_handler import EvasionHandler
from labs.lab3.enemy.armored_enemy import ArmoredEnemy
from labs.lab3.enemy.dragon import Dragon
from labs.lab3.enemy.goblin import Goblin
from labs.lab3.enemy.haunted_weapon import HauntedWeapon
from labs.lab3.enemy.legendary_enemy import LegendaryEnemy
from labs.lab3.enemy.windfury_enemy import WindfuryEnemy
from labs.lab3.event.game_event import GameEvent
from labs.lab3.event.game_event_publisher import GameEventPublisher
from labs.lab3.event.game_event_type import GameEventType
from labs.lab3.game.game_facade import GameFacade
from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import (
    CHAINMAIL, ELVEN_BOW, IRON_SWORD, create_default_catalog,
)
from labs.lab3.item.enchantment import FIERY, WARDING
from labs.lab3.progress.achievement import Achievement
from labs.lab3.progress.achievement_tracker import AchievementTracker
from labs.lab3.progress.expedition_journal import ExpeditionJournal
from labs.lab3.storage.caching_hero_repository import CachingHeroRepository
from labs.lab3.storage.file_hero_repository import FileHeroRepository
from labs.lab3.tactic.action import Action
from labs.lab3.tactic.aggressive_tactic import AggressiveTactic
from labs.lab3.tactic.balanced_tactic import BalancedTactic
from labs.lab3.tactic.cautious_tactic import CautiousTactic
from labs.lab3.world.forest import Forest
from labs.lab3.world.haunted_manor import HauntedManor


class Lab4Tests(unittest.TestCase):
    def setUp(self):
        self.catalog = create_default_catalog()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.save_file = Path(self.directory.name) / 'saves' / 'heroes.json'
        Dice().reseed(7)

    def hero(self, hero_class=HeroClass.WARRIOR, level=1, name='Артур', gold=50):
        return (Hero.Builder().set_name(name).set_hero_class(hero_class)
                .set_starter_kit(hero_class.starter_kit(self.catalog))
                .set_level(level).set_gold(gold).build())

    def event(self):
        hero = self.hero()
        report = Forest(self.catalog).explore(hero, seed=7)
        self.assertEqual(report.battle.outcome, Outcome.VICTORY)
        return GameEvent(GameEventType.VICTORY, hero, report)

    def test_chain_armor_then_barrier_depletes_across_hits(self):
        chain = ArmorHandler(0.3)
        chain.set_next(BarrierHandler(30))
        results = []
        for _ in range(3):
            damage = Damage(30)
            chain.handle(damage)
            results.append((damage.amount, damage.absorbed))
        self.assertEqual(results, [(0, 21), (12, 9), (21, 0)])

    def test_evasion_stops_chain_and_preserves_barrier(self):
        chain = EvasionHandler(0.5)
        chain.set_next(ArmorHandler(0.3)).set_next(BarrierHandler(30))
        with patch.object(Dice, 'chance', side_effect=[True, False]):
            missed, hit = Damage(30), Damage(30)
            chain.handle(missed)
            chain.handle(hit)
        self.assertEqual((missed.amount, missed.evaded, missed.absorbed), (0, True, 0))
        self.assertEqual((hit.amount, hit.absorbed), (0, 21))

    def test_rest_restores_health_and_mage_barrier(self):
        hero = self.hero(HeroClass.MAGE)
        self.assertEqual(hero.receive_hit(30).amount, 0)
        self.assertEqual(hero.receive_hit(30).amount, 24)
        hero.rest()
        self.assertEqual(hero.health, hero.max_health)
        self.assertEqual(hero.receive_hit(30).absorbed, 27)

    def test_level_unlocks_class_defense_on_rest(self):
        for hero_class, level, barrier in (
            (HeroClass.WARRIOR, 3, 20),
            (HeroClass.RANGER, 5, 15),
            (HeroClass.MAGE, 3, 30),
        ):
            with self.subTest(hero_class=hero_class), patch.object(Dice, 'chance', return_value=False):
                hero = self.hero(hero_class, level - 1)
                hero.gain_experience(hero.experience_to_next_level)
                hero.rest()
                self.assertEqual(hero.receive_hit(100).absorbed, barrier)

    def test_equipping_armor_rebuilds_defense(self):
        hero = self.hero()
        armor = self.catalog.create_armor(CHAINMAIL)
        armor.enchant(WARDING)
        hero.add_item(armor)
        hero.equip(armor)
        self.assertEqual(hero.receive_hit(100).amount, 60)

    def test_legendary_windfury_composes_damage_crit_and_rewards(self):
        base = Goblin()
        with patch.object(base, 'roll_damage', side_effect=[Hit(6, False), Hit(10, True)]), \
                patch.object(base, 'roll_gold_reward', return_value=20):
            enemy = LegendaryEnemy(WindfuryEnemy(base))
            self.assertEqual(enemy.roll_damage(), Hit(32, True))
            self.assertEqual((enemy.experience_reward, enemy.roll_gold_reward()), (120, 60))
            self.assertEqual(enemy.code, 'goblin')

    def test_armored_dragon_applies_both_layers_of_defense(self):
        base = Dragon()
        enemy = ArmoredEnemy(LegendaryEnemy(WindfuryEnemy(base)))
        self.assertEqual(enemy.receive_hit(20).amount, 8)
        self.assertEqual(enemy.health, base.health)
        self.assertEqual(enemy.health, 252)
        self.assertEqual(enemy.experience_reward, 1500)
        self.assertEqual(enemy.code, 'dragon')

    def test_armored_enemy_handles_zero_and_rejects_negative(self):
        enemy = ArmoredEnemy(Goblin())
        self.assertEqual(enemy.receive_hit(0).amount, 0)
        with self.assertRaises(ValueError):
            enemy.receive_hit(-1)
        self.assertEqual(enemy.health, enemy.max_health)

    def test_location_combines_elite_modifiers(self):
        dice = Mock()
        dice.chance.side_effect = [True, True, True]
        enemy = Forest(self.catalog)._make_elite(Goblin(), dice)
        self.assertEqual(enemy.experience_reward, 120)
        self.assertEqual(enemy.receive_hit(20).amount, 10)
        self.assertIn('Легендарный', enemy.name)
        self.assertIn('Неистовый', enemy.name)

    def test_adapter_delegates_weapon_hit_and_adds_enemy_state(self):
        weapon = self.catalog.create_weapon(ELVEN_BOW)
        enemy = HauntedWeapon(weapon)
        with patch.object(weapon, 'roll_damage', return_value=Hit(28, True)) as roll:
            self.assertEqual(enemy.roll_damage(), Hit(28, True))
            roll.assert_called_once_with()
        self.assertEqual((enemy.max_health, enemy.experience_reward), (70, 45))
        self.assertEqual(enemy.receive_hit(15).amount, 15)
        self.assertEqual(enemy.health, 55)
        self.assertEqual(weapon.damage, 14)

    def test_manor_adapts_each_weapon_from_catalog(self):
        manor = HauntedManor(self.catalog)
        for code in manor.HAUNTED_WEAPONS:
            with self.subTest(code=code), patch.object(Dice, 'pick', return_value=code):
                enemy = manor._create_enemy()
                self.assertIsInstance(enemy, HauntedWeapon)
                self.assertEqual(enemy.max_health, self.catalog.create_weapon(code).damage * 5)

    def test_strategy_decisions_at_health_thresholds(self):
        hero, enemy = Mock(health=39, max_health=100), Mock(health=40)
        self.assertEqual(BalancedTactic().choose_action(2, hero, enemy), Action.ATTACK)
        self.assertEqual(AggressiveTactic().choose_action(2, hero, enemy), Action.POWER_STRIKE)
        self.assertEqual(CautiousTactic().choose_action(2, hero, enemy), Action.DEFEND)
        self.assertEqual(CautiousTactic().choose_action(3, hero, enemy), Action.ATTACK)
        hero.health = 40
        self.assertEqual(AggressiveTactic().choose_action(2, hero, enemy), Action.ATTACK)
        self.assertEqual(CautiousTactic().choose_action(2, hero, enemy), Action.ATTACK)

    def test_battle_uses_strategy_and_emits_action_events(self):
        hero = self.hero()
        enemy = Goblin()
        tactic = Mock()
        tactic.choose_action.return_value = Action.POWER_STRIKE
        report = Battle(hero, enemy, tactic).run()
        self.assertEqual(report.events[0].type, EventType.POWER_STRIKE)
        self.assertEqual(report.events[1].amount, 18)
        self.assertEqual(report.events[-1].type, EventType.DEATH)
        self.assertGreater(tactic.choose_action.call_count, 0)

    def test_battle_records_absorption_and_evasion(self):
        mage = self.hero(HeroClass.MAGE)
        report = Battle(mage, Goblin()).run()
        self.assertIn(EventType.ABSORB, [e.type for e in report.events])
        ranger = self.hero(HeroClass.RANGER)
        with patch.object(Dice, 'chance', return_value=True):
            report = Battle(ranger, Goblin()).run()
        self.assertIn(EventType.EVADE, [e.type for e in report.events])
        self.assertEqual(ranger.health, ranger.max_health)

    def test_expedition_retains_selected_tactic(self):
        report = Forest(self.catalog).explore(self.hero(), seed=7, tactic=CautiousTactic())
        self.assertEqual((report.seed, report.tactic_code), (7, 'cautious'))

    def test_publisher_filters_events_and_unsubscribes(self):
        publisher = GameEventPublisher()
        victory, defeat = Mock(), Mock()
        publisher.subscribe(GameEventType.VICTORY, victory)
        publisher.subscribe(GameEventType.DEFEAT, defeat)
        event = self.event()
        publisher.publish(event)
        victory.on_event.assert_called_once_with(event)
        defeat.on_event.assert_not_called()
        publisher.unsubscribe(GameEventType.VICTORY, victory)
        publisher.publish(event)
        self.assertEqual(victory.on_event.call_count, 1)

    def test_unsubscribe_during_notification_does_not_skip_next_listener(self):
        publisher = GameEventPublisher()
        first, second = Mock(), Mock()
        first.on_event.side_effect = lambda event: publisher.unsubscribe(event.type, first)
        publisher.subscribe(GameEventType.VICTORY, first)
        publisher.subscribe(GameEventType.VICTORY, second)
        publisher.publish(self.event())
        second.on_event.assert_called_once()

    def test_achievements_unlock_all_conditions_without_duplicates(self):
        event = self.event()
        hero = event.hero
        tracker = AchievementTracker()
        loot = self.catalog.create_weapon(IRON_SWORD)
        loot.enchant(FIERY)
        report = replace(event.expedition,
                         battle=replace(event.expedition.battle,
                                        enemy=replace(event.expedition.battle.enemy, code='dragon')),
                         rewards=replace(event.expedition.rewards, loot=loot))
        event = replace(event, expedition=report)
        tracker.on_event(event)
        tracker.on_event(event)
        hero.gain_experience(1000)
        tracker.on_event(replace(event, type=GameEventType.LEVEL_UP))
        self.assertEqual(set(hero.achievements), set(Achievement))
        self.assertEqual(len(hero.achievements), 4)

    def test_journal_keeps_heroes_separate_and_returns_tuple(self):
        journal = ExpeditionJournal()
        event = self.event()
        journal.on_event(event)
        journal.on_event(replace(event, hero=self.hero(name='Мерлин')))
        self.assertEqual(journal.get_entries('Артур'), (event.expedition,))
        self.assertEqual(journal.get_entries('Мерлин'), (event.expedition,))
        self.assertEqual(journal.get_entries('Нет героя'), ())

    def test_repository_round_trip_including_enchantments_and_achievements(self):
        repo = FileHeroRepository(self.save_file, self.catalog)
        hero = self.hero(level=3, gold=500)
        hero.gain_experience(42)
        hero.weapon.enchant(FIERY)
        armor = self.catalog.create_armor(CHAINMAIL)
        armor.enchant(WARDING)
        hero.add_item(armor)
        hero.unlock(Achievement.FIRST_BLOOD)
        repo.save(hero)
        restored = repo.find_by_name(hero.name)
        self.assertIsNot(restored, hero)
        self.assertEqual((restored.name, restored.level, restored.experience, restored.gold),
                         ('Артур', 3, 42, 500))
        self.assertEqual(restored.weapon.enchantments, (FIERY,))
        self.assertEqual(restored.inventory[0].enchantments, (WARDING,))
        self.assertEqual(restored.achievements, (Achievement.FIRST_BLOOD,))
        restored.weapon.enchant(FIERY)
        self.assertEqual(repo.find_by_name(hero.name).weapon.enchantments, (FIERY,))

    def test_repository_updates_one_hero_and_preserves_others(self):
        repo = FileHeroRepository(self.save_file, self.catalog)
        first, second = self.hero(), self.hero(name='Мерлин')
        repo.save(first)
        repo.save(second)
        first.add_gold(100)
        repo.save(first)
        self.assertEqual(len(repo.find_all()), 2)
        self.assertEqual(repo.find_by_name('Артур').gold, 150)
        self.assertEqual(repo.find_by_name('Мерлин').gold, 50)

    def test_repository_missing_empty_and_invalid_files(self):
        repo = FileHeroRepository(self.save_file, self.catalog)
        self.assertEqual(repo.find_all(), [])
        self.save_file.parent.mkdir()
        self.save_file.write_text('', encoding='utf-8')
        self.assertEqual(repo.find_all(), [])
        for content in ('{broken', '{}'):
            self.save_file.write_text(content, encoding='utf-8')
            with self.subTest(content=content), self.assertRaises(ValueError):
                repo.find_all()
            self.assertEqual(self.save_file.read_text(encoding='utf-8'), content)

    def test_proxy_loads_lazily_once_and_keeps_object_identity(self):
        target = Mock()
        hero = self.hero()
        target.find_all.return_value = [hero]
        proxy = CachingHeroRepository(target)
        target.find_all.assert_not_called()
        self.assertIs(proxy.find_by_name(hero.name), hero)
        self.assertIs(proxy.find_by_name(hero.name), hero)
        self.assertIsNone(proxy.find_by_name('нет'))
        self.assertEqual(proxy.find_all(), [hero])
        target.find_all.assert_called_once_with()
        result = proxy.find_all()
        result.clear()
        self.assertEqual(proxy.find_all(), [hero])

    def test_proxy_save_updates_file_and_cache(self):
        repo = FileHeroRepository(self.save_file, self.catalog)
        proxy = CachingHeroRepository(repo)
        hero = self.hero()
        proxy.save(hero)
        hero.add_gold(100)
        proxy.save(hero)
        self.assertIs(proxy.find_by_name(hero.name), hero)
        self.assertEqual(repo.find_by_name(hero.name).gold, 150)

    def test_facade_create_duplicate_and_unknown_codes(self):
        game = GameFacade(self.save_file)
        game.create_hero('Артур', 'warrior')
        with self.assertRaises(ValueError):
            game.create_hero('Артур', 'mage')
        with self.assertRaises(ValueError):
            game.get_hero('нет')
        for action in (lambda: game.get_tactic('нет'), lambda: game.get_location('нет'),
                       lambda: game.create_hero('Мерлин', 'нет')):
            with self.assertRaises(UnknownCodeError):
                action()
        self.assertEqual(len(game.heroes), 1)
        self.assertEqual(len(game.locations), 4)
        self.assertEqual(len(game.tactics), 3)

    def test_facade_expedition_notifies_and_persists_achievements(self):
        game = GameFacade(self.save_file)
        hero = game.create_hero('Артур', 'warrior')
        with patch.object(Dice, 'next_seed', return_value=7):
            report = game.explore('Артур', 'forest', 'balanced')
        self.assertEqual(report.battle.outcome, Outcome.VICTORY)
        self.assertIn(Achievement.FIRST_BLOOD, hero.achievements)
        self.assertEqual(game.get_journal('Артур'), (report,))
        reloaded = GameFacade(self.save_file)
        self.assertIn(Achievement.FIRST_BLOOD, reloaded.get_hero('Артур').achievements)
        self.assertEqual(reloaded.get_hero('Артур').gold, hero.gold)
        # По методичке журнал живёт только в текущем сеансе.
        self.assertEqual(reloaded.get_journal('Артур'), ())

    def test_facade_level_up_notifies_once_in_journal(self):
        game = GameFacade(self.save_file)
        hero = game.create_hero('Артур', 'warrior')
        hero.gain_experience(980)
        with patch.object(Dice, 'next_seed', return_value=7):
            game.explore(hero.name, 'forest', 'balanced')
        self.assertEqual(hero.level, 5)
        self.assertIn(Achievement.VETERAN, hero.achievements)
        self.assertEqual(len(game.get_journal(hero.name)), 1)
        self.assertIn(Achievement.VETERAN, GameFacade(self.save_file).get_hero(hero.name).achievements)

    def test_facade_defeat_persists_penalty_and_journal(self):
        game = GameFacade(self.save_file)
        game.create_hero('Артур', 'warrior')
        with patch.object(Dice, 'next_seed', return_value=7):
            report = game.explore('Артур', 'dragon-lair', 'balanced')
        self.assertEqual(report.battle.outcome, Outcome.DEFEAT)
        self.assertEqual(game.get_journal('Артур'), (report,))
        self.assertEqual(GameFacade(self.save_file).get_hero('Артур').gold, 25)
        self.assertEqual(game.get_hero('Артур').achievements, ())

    def test_facade_trade_and_equipment_survive_restart(self):
        game = GameFacade(self.save_file)
        hero = game.create_hero('Артур', 'warrior')
        hero.add_gold(500)
        weapon = game.buy(hero.name, IRON_SWORD)
        old_code = hero.weapon.code
        game.equip(hero.name, 0)
        self.assertIs(hero.weapon, weapon)
        restored = GameFacade(self.save_file).get_hero(hero.name)
        self.assertEqual(restored.weapon.code, IRON_SWORD)
        self.assertEqual(restored.inventory[0].code, old_code)
        price = game.sell(hero.name, 0)
        restored = GameFacade(self.save_file).get_hero(hero.name)
        self.assertEqual(restored.inventory, ())
        self.assertEqual(restored.gold, 550 - weapon.price + price)

    def test_console_save_resume_and_journal(self):
        root = Path(__file__).resolve().parents[1]
        env = {**os.environ, 'PYTHONPATH': str(root)}
        command = [sys.executable, '-X', 'utf8', '-m', 'labs.lab3.main']
        first = subprocess.run(command, cwd=self.directory.name, env=env,
                               input='1\nСамир\n1\n2\n3\n4\n0\n',
                               text=True, encoding='utf-8', capture_output=True, timeout=10)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn('Проклятый особняк', first.stdout)
        self.assertIn('тактика "Осторожность"', first.stdout)
        snapshot = self.save_file.read_text(encoding='utf-8')
        self.assertEqual(json.loads(snapshot)[0]['name'], 'Самир')
        second = subprocess.run(command, cwd=self.directory.name, env=env, input='1\n0\n',
                                text=True, encoding='utf-8', capture_output=True, timeout=10)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn('Выберите сохраненного героя', second.stdout)
        self.assertIn('Самир разбивает лагерь', second.stdout)
        self.assertNotIn('Введите имя', second.stdout)
        self.assertEqual(self.save_file.read_text(encoding='utf-8'), snapshot)


if __name__ == '__main__':
    unittest.main(verbosity=2)
