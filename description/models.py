from django.db import models
from django.urls import reverse


class Position(models.Model):
    name = models.CharField('Позиция', max_length=50)

    class Meta:
        verbose_name = 'Позиция'
        verbose_name_plural = 'Позиции'
        ordering = ['pk']

    def __str__(self):
        return self.name


class Attribute(models.Model):
    name = models.CharField('Атрибут', max_length=50)

    class Meta:
        verbose_name = 'Атрибут'
        verbose_name_plural = 'Атрибуты'
        ordering = ['pk']

    def __str__(self):
        return self.name


class Hero(models.Model):
    class AttackType(models.TextChoices):
        MELEE = 'melee', 'Ближний бой'
        RANGED = 'ranged', 'Дальний бой'

    name = models.CharField('Имя героя', max_length=100)
    slug = models.SlugField('Адрес страницы', unique=True)
    image = models.CharField('Путь к изображению', max_length=255)
    short_description = models.TextField('Краткое описание')
    description = models.TextField('Полное описание')
    is_published = models.BooleanField('Опубликован', default=True)
    is_on_main = models.BooleanField('На главной', default=False)
    positions = models.ManyToManyField(
        Position,
        verbose_name='Позиции',
        blank=True,
    )
    attribute = models.ForeignKey(
        Attribute,
        on_delete=models.PROTECT,
        verbose_name='Атрибут',
        null=True,
        blank=True,
    )

    # Характеристики героя на первом уровне.
    # Заполняются командой import_hero_stats или вручную в админке.
    attack_type = models.CharField(
        'Тип атаки', max_length=10, choices=AttackType.choices, blank=True,
    )
    strength = models.PositiveSmallIntegerField('Сила', null=True, blank=True)
    strength_gain = models.FloatField('Прирост силы', null=True, blank=True)
    agility = models.PositiveSmallIntegerField('Ловкость', null=True, blank=True)
    agility_gain = models.FloatField('Прирост ловкости', null=True, blank=True)
    intelligence = models.PositiveSmallIntegerField('Интеллект', null=True, blank=True)
    intelligence_gain = models.FloatField('Прирост интеллекта', null=True, blank=True)
    health = models.PositiveSmallIntegerField('Здоровье', null=True, blank=True)
    mana = models.PositiveSmallIntegerField('Мана', null=True, blank=True)
    armor = models.FloatField('Броня', null=True, blank=True)
    damage_min = models.PositiveSmallIntegerField('Урон, минимум', null=True, blank=True)
    damage_max = models.PositiveSmallIntegerField('Урон, максимум', null=True, blank=True)
    attack_range = models.PositiveSmallIntegerField('Дальность атаки', null=True, blank=True)
    move_speed = models.PositiveSmallIntegerField('Скорость передвижения', null=True, blank=True)

    class Meta:
        verbose_name = 'Герой'
        verbose_name_plural = 'Герои'
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('description:hero_detail', kwargs={'slug': self.slug})

    @property
    def main_stats(self):
        """Сила, ловкость и интеллект: (название, значение, прирост)."""
        stats = [
            ('Сила', self.strength, self.strength_gain),
            ('Ловкость', self.agility, self.agility_gain),
            ('Интеллект', self.intelligence, self.intelligence_gain),
        ]
        return [stat for stat in stats if stat[1] is not None]

    @property
    def other_stats(self):
        """Остальные заполненные характеристики: (название, значение)."""
        damage = None
        if self.damage_min is not None and self.damage_max is not None:
            damage = f'{self.damage_min}–{self.damage_max}'

        stats = [
            ('Здоровье', self.health),
            ('Мана', self.mana),
            ('Урон', damage),
            ('Броня', None if self.armor is None else round(self.armor, 1)),
            ('Скорость', self.move_speed),
            ('Дальность атаки', self.attack_range),
            ('Тип атаки', self.get_attack_type_display() or None),
        ]
        return [stat for stat in stats if stat[1] is not None]


class Ability(models.Model):
    ICON_URL = (
        'https://cdn.cloudflare.steamstatic.com/apps/dota2/images/'
        'dota_react/abilities/{}.png'
    )

    hero = models.ForeignKey(
        Hero,
        on_delete=models.CASCADE,
        related_name='abilities',
        verbose_name='Герой',
    )
    name = models.CharField('Название', max_length=100)
    key = models.SlugField(
        'Код в игре',
        max_length=100,
        blank=True,
        help_text='Например, juggernaut_blade_fury. По нему подбирается иконка.',
    )
    description = models.TextField('Описание')
    cooldown = models.CharField('Перезарядка', max_length=100, blank=True)
    mana_cost = models.CharField('Расход маны', max_length=100, blank=True)
    is_ultimate = models.BooleanField('Ультимейт', default=False)
    is_innate = models.BooleanField('Врождённая', default=False)
    order = models.PositiveSmallIntegerField('Порядок', default=0)

    class Meta:
        verbose_name = 'Способность'
        verbose_name_plural = 'Способности'
        ordering = ['order', 'pk']

    def __str__(self):
        return self.name

    @property
    def icon_url(self):
        # У врождённых способностей в игре одна общая иконка.
        if self.is_innate:
            return self.ICON_URL.replace('abilities/{}', 'icons/innate_icon')
        return self.ICON_URL.format(self.key) if self.key else ''
