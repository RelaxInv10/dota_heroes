from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .management.commands.import_hero_stats import clean_description, format_values
from .models import Ability, Attribute, Hero, Position


def make_hero(name, slug, **kwargs):
    return Hero.objects.create(
        name=name, slug=slug, image='img/logo.png',
        short_description='Кратко', description='Подробно', **kwargs,
    )


def make_api_ability(**kwargs):
    ability = {
        'name': 'hero_fire', 'name_loc': 'Fire', 'desc_loc': 'Огонь', 'type': 1,
        'ability_is_innate': False, 'cast_ranges': [0], 'cooldowns': [30.0, 26.0],
        'durations': [0], 'channel_times': [0], 'cast_points': [0],
        'mana_costs': [100], 'damages': [0], 'special_values': [],
    }
    return ability | kwargs


class HeroPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.strength = Attribute.objects.create(name='Сила')
        cls.agility = Attribute.objects.create(name='Ловкость')
        cls.mid = Position.objects.create(name='Мид')
        cls.pudge = make_hero('Pudge', 'pudge', attribute=cls.strength)
        cls.sniper = make_hero('Sniper', 'sniper', attribute=cls.agility)
        cls.sniper.positions.add(cls.mid)
        cls.hidden = make_hero('Hidden', 'hidden', is_published=False)
        cls.url = reverse('description:heroes')

    def search(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return [hero.name for hero in response.context['hero_list']]

    def test_list_shows_only_published(self):
        self.assertEqual(self.search(), ['Pudge', 'Sniper'])

    def test_search_and_filters(self):
        self.assertEqual(self.search(q='pud'), ['Pudge'])
        self.assertEqual(self.search(attribute=self.agility.pk), ['Sniper'])
        self.assertEqual(self.search(position=self.mid.pk), ['Sniper'])
        self.assertEqual(self.search(q='pudge', position=self.mid.pk), [])

    def test_search_and_filter_links_keep_each_other(self):
        response = self.client.get(self.url, {'q': 'sni', 'attribute': self.agility.pk})
        self.assertContains(
            response, f'<input type="hidden" name="attribute" value="{self.agility.pk}">', html=True)
        self.assertContains(
            response, f'?q=sni&amp;attribute={self.agility.pk}&amp;position={self.mid.pk}')

    def test_search_does_not_reveal_hidden_hero(self):
        self.assertEqual(self.search(q='hidden'), [])

    def test_bad_filter_values_are_ignored(self):
        for value in ('abc', '999', '-1', "1' OR 1=1", '9' * 50, '\x00'):
            with self.subTest(value=value):
                self.assertEqual(len(self.search(attribute=value, position=value)), 2)
        self.search(q='\x00')
        self.search(q='a' * 500)

    def test_search_query_is_escaped(self):
        response = self.client.get(self.url, {'q': '"><script>alert(1)</script>'})
        self.assertNotContains(response, '<script>')

    def test_detail_shows_stats_and_escaped_ability(self):
        self.pudge.health = 700
        self.pudge.save()
        Ability.objects.create(hero=self.pudge, name='Hook', description='<script>x</script>')
        response = self.client.get(self.pudge.get_absolute_url())
        self.assertContains(response, 'Hook')
        self.assertContains(response, '700')
        self.assertNotContains(response, '<script>')

    def test_detail_without_stats(self):
        response = self.client.get(self.sniper.get_absolute_url())
        self.assertNotContains(response, 'Характеристики')

    def test_hidden_and_missing_heroes_return_404(self):
        for url in ('/heroes/hidden/', '/heroes/nobody/',
                    f'/description/heroes/{self.hidden.pk}/'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_old_urls_redirect(self):
        self.assertRedirects(
            self.client.get('/description/heroes/'), '/heroes/', status_code=301)
        self.assertRedirects(
            self.client.get(f'/description/heroes/{self.pudge.pk}/'),
            '/heroes/pudge/', status_code=301)


class ImportHeroStatsTests(TestCase):
    def test_format_values(self):
        self.assertEqual(format_values([30.0, 26.5]), '30 / 26.5')
        self.assertEqual(format_values([0, 0]), '')
        self.assertEqual(format_values([5, 5]), '5')

    def test_description_placeholders_and_tags(self):
        ability = make_api_ability(
            desc_loc="<font color='#fff'>Лёд</font>: +%Slow%%% и 10%% за %AbilityCooldown% сек.",
            special_values=[{'name': 'slow', 'values_float': [40]}],
        )
        self.assertEqual(clean_description(ability), 'Лёд: +40% и 10% за 30 / 26 сек.')

    def test_import_is_repeatable_and_keeps_manual_abilities(self):
        hero = make_hero('Pudge', 'pudge')
        Ability.objects.create(hero=hero, name='Моя', description='Вручную')
        data = {
            'attack_capability': 1, 'str_base': 25, 'str_gain': 3, 'agi_base': 11,
            'agi_gain': 1.4, 'int_base': 16, 'int_gain': 1.8, 'max_health': 700,
            'max_mana': 267, 'armor': 1.8, 'damage_min': 70, 'damage_max': 76,
            'attack_range': 150, 'movement_speed': 280, 'primary_attr': 0,
            'abilities': [make_api_ability()],
        }

        def fake_fetch(endpoint, **params):
            return [{'name_loc': 'Pudge', 'id': 14}] if endpoint == 'herolist' else [data]

        path = 'description.management.commands.import_hero_stats.fetch'
        with patch(path, fake_fetch):
            for _ in range(2):
                call_command('import_hero_stats', stdout=StringIO())

        hero.refresh_from_db()
        self.assertEqual(hero.health, 700)
        self.assertEqual({a.name for a in hero.abilities.all()}, {'Моя', 'Fire'})
