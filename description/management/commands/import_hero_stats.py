"""Загружает характеристики и способности героев с официального сайта Dota 2.

Обновляет только тех героев, которые уже есть в базе. Имя, описание,
атрибут и позиции не меняются.
"""
import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.html import strip_tags

from description.models import Ability, Hero

API_URL = 'https://www.dota2.com/datafeed/'
ATTRIBUTES = {0: 'Сила', 1: 'Ловкость', 2: 'Интеллект', 3: 'Универсал'}
ULTIMATE = 1
WORKERS = 4
LOAD_ERRORS = (URLError, TimeoutError, ValueError, KeyError, IndexError)


def fetch(endpoint, **params):
    params['language'] = 'russian'
    request = Request(
        f'{API_URL}{endpoint}?{urlencode(params)}',
        headers={'User-Agent': 'Mozilla/5.0'},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)['result']['data']['heroes']


def format_values(values):
    """[30.0, 26.0] -> '30 / 26'. Одни нули означают, что значения нет."""
    if not any(values):
        return ''
    texts = [f'{round(value, 2):g}' for value in values]
    if len(set(texts)) == 1:
        return texts[0]
    return ' / '.join(texts)


def clean_description(ability):
    """Подставляет числа вместо %name% и убирает HTML-теги."""
    values = {
        'abilitycastrange': ability['cast_ranges'],
        'abilitycooldown': ability['cooldowns'],
        'abilityduration': ability['durations'],
        'abilitychanneltime': ability['channel_times'],
        'abilitycastpoint': ability['cast_points'],
        'abilitymanacost': ability['mana_costs'],
        'abilitydamage': ability['damages'],
    }
    for special in ability['special_values']:
        values[special['name'].lower()] = special['values_float']

    def replace(match):
        # Замедления в игре хранятся со знаком минус, в тексте он не нужен
        numbers = [abs(value) for value in values.get(match[1].lower(), [])]
        return format_values(numbers) or '0'

    # Сначала %name%, потом %% -> %: в тексте встречается и %name%%%
    text = re.sub(r'%(\w+)%', replace, ability['desc_loc']).replace('%%', '%')
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = html.unescape(strip_tags(text))
    return re.sub(r'\n{3,}', '\n\n', text).strip()


class Command(BaseCommand):
    help = 'Загружает характеристики и способности героев с dota2.com'

    def handle(self, *args, **options):
        try:
            game_ids = {hero['name_loc'].lower(): hero['id'] for hero in fetch('herolist')}
        except LOAD_ERRORS as error:
            raise CommandError(f'Не удалось получить список героев: {error}')

        heroes = list(Hero.objects.select_related('attribute'))
        with ThreadPoolExecutor(WORKERS) as pool:
            downloads = {
                hero.pk: pool.submit(fetch, 'herodata', hero_id=game_ids[hero.name.lower()])
                for hero in heroes
                if hero.name.lower() in game_ids
            }

        failed = []
        for hero in heroes:
            if hero.pk not in downloads:
                failed.append(hero.name)
                self.stderr.write(f'{hero.name}: нет на dota2.com, пропускаю')
                continue

            try:
                data = downloads[hero.pk].result()[0]
                self.update_hero(hero, data)
            except LOAD_ERRORS as error:
                failed.append(hero.name)
                self.stderr.write(f'{hero.name}: ошибка загрузки ({error})')
                continue

            self.stdout.write(f'{hero.name}: способностей — {hero.abilities.count()}')

            game_attribute = ATTRIBUTES.get(data['primary_attr'])
            if hero.attribute and hero.attribute.name != game_attribute:
                self.stderr.write(
                    f'{hero.name}: на сайте атрибут «{hero.attribute.name}», '
                    f'в игре «{game_attribute}»'
                )

        if failed:
            raise CommandError(f'Не обновлены: {", ".join(failed)}')
        self.stdout.write(self.style.SUCCESS('Готово'))

    @transaction.atomic
    def update_hero(self, hero, data):
        is_melee = data['attack_capability'] == 1
        hero.attack_type = Hero.AttackType.MELEE if is_melee else Hero.AttackType.RANGED
        hero.strength = data['str_base']
        hero.strength_gain = round(data['str_gain'], 2)
        hero.agility = data['agi_base']
        hero.agility_gain = round(data['agi_gain'], 2)
        hero.intelligence = data['int_base']
        hero.intelligence_gain = round(data['int_gain'], 2)
        hero.health = data['max_health']
        hero.mana = data['max_mana']
        hero.armor = round(data['armor'], 2)
        hero.damage_min = data['damage_min']
        hero.damage_max = data['damage_max']
        hero.attack_range = data['attack_range']
        hero.move_speed = data['movement_speed']
        hero.save()

        # Способности без кода добавлены вручную, их не трогаем.
        hero.abilities.exclude(key='').delete()
        Ability.objects.bulk_create(
            Ability(
                hero=hero,
                key=ability['name'],
                name=ability['name_loc'],
                description=clean_description(ability),
                cooldown=format_values(ability['cooldowns']),
                mana_cost=format_values(ability['mana_costs']),
                is_ultimate=ability['type'] == ULTIMATE,
                is_innate=ability['ability_is_innate'],
                order=order,
            )
            for order, ability in enumerate(data['abilities'], start=1)
            if ability['name_loc'] and ability['desc_loc']
        )
