"""Добавляет в базу демонстрационные новости, которые раньше были в шаблоне."""
from datetime import datetime

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Category, News

CATEGORIES = {
    'updates': 'Обновление',
    'heroes': 'Герои',
    'gameplay': 'Игровой процесс',
    'community': 'Сообщество',
    'tournaments': 'Турниры',
}

# slug, заголовок, категория, картинка, дата, текст
NEWS = [
    ('new-dota-update', 'Новое обновление Dota 2', 'updates', 'dota2_news.jpg', (2026, 9, 19),
     'В игре появились новые изменения, исправления баланса и другие интересные '
     'нововведения. Узнай подробнее о последних изменениях Dota 2.'),
    ('juggernaut-changes', 'Изменения Juggernaut', 'heroes', 'juggernaut.png', (2026, 9, 19),
     'Герой получил несколько изменений способностей и характеристик.'),
    ('pudge-in-the-spotlight', 'Pudge снова в центре внимания', 'heroes', 'pudge.png', (2026, 9, 19),
     'Игроки обсуждают изменения героя и новые способы его использования.'),
    ('invoker-ability-changes', 'Изменения способностей Invoker', 'updates', 'invoker.png', (2026, 9, 19),
     'Разработчики внесли изменения в способности знаменитого мага.'),
    ('map-changes', 'Новые изменения карты', 'gameplay', 'Minimap.jpg', (2026, 9, 19),
     'На карте появились новые элементы, которые изменили привычный игровой процесс.'),
    ('best-meta-heroes', 'Лучшие герои текущей меты', 'community', 'antimage.png', (2026, 9, 21),
     'Разбираем героев, которых игроки чаще всего выбирают в последнее время.'),
    ('big-dota-tournament', 'Крупный турнир по Dota 2', 'tournaments', 'TI2026.png', (2026, 8, 23),
     'Лучшие команды мира встретились в очередном крупном турнире.'),
]


class Command(BaseCommand):
    help = 'Добавляет демонстрационные новости (повторный запуск безопасен)'

    def handle(self, *args, **options):
        created_count = 0

        for slug, title, category_slug, image, date, summary in NEWS:
            if News.objects.filter(slug=slug).exists():
                continue

            category, _ = Category.objects.get_or_create(
                slug=category_slug,
                defaults={'name': CATEGORIES[category_slug]},
            )
            news = News(
                slug=slug,
                title=title,
                category=category,
                summary=summary,
                published_at=timezone.make_aware(datetime(*date, 12)),
                is_featured=slug == 'new-dota-update',
            )
            with (settings.BASE_DIR / 'static' / 'img' / image).open('rb') as file:
                news.image.save(image, File(file))
            created_count += 1

        self.stdout.write(self.style.SUCCESS(f'Добавлено новостей: {created_count}'))
