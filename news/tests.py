import tempfile
from datetime import timedelta
from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, News


def make_png():
    file = BytesIO()
    Image.new('RGB', (2, 2)).save(file, 'PNG')
    return file.getvalue()


class NewsPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.heroes = Category.objects.create(name='Герои', slug='heroes')
        cls.updates = Category.objects.create(name='Обновление', slug='updates')
        cls.news = cls.make_news('first')
        cls.draft = cls.make_news('draft', is_published=False)
        cls.future = cls.make_news('future', published_at=timezone.now() + timedelta(days=1))

    @classmethod
    def make_news(cls, slug, **kwargs):
        kwargs.setdefault('category', cls.heroes)
        return News.objects.create(slug=slug, title=f'Title {slug}', summary='Кратко', **kwargs)

    def test_list_hides_drafts_and_future_news(self):
        response = self.client.get(reverse('news:list'))
        self.assertContains(response, 'Title first')
        self.assertNotContains(response, 'Title draft')
        self.assertNotContains(response, 'Title future')

    def test_drafts_and_future_news_return_404(self):
        self.assertEqual(self.client.get(self.news.get_absolute_url()).status_code, 200)
        for news in (self.draft, self.future):
            with self.subTest(news=news.slug):
                self.assertEqual(self.client.get(news.get_absolute_url()).status_code, 404)

    def test_category_filter(self):
        self.make_news('patch', category=self.updates)
        response = self.client.get(reverse('news:category', args=['updates']))
        self.assertContains(response, 'Title patch')
        self.assertNotContains(response, 'Title first')
        self.assertEqual(self.client.get('/news/category/none/').status_code, 404)

    def test_featured_news_is_not_duplicated(self):
        self.make_news('main', is_featured=True)
        response = self.client.get(reverse('news:list'))
        self.assertContains(response, 'Title main', count=1)

    def test_pagination_accepts_bad_page(self):
        for number in range(15):
            self.make_news(f'n{number}')
        for page in ('2', '999', 'abc', '-1'):
            with self.subTest(page=page):
                response = self.client.get(reverse('news:list'), {'page': page})
                self.assertEqual(response.status_code, 200)

    def test_text_is_escaped(self):
        news = self.make_news('xss', text='<script>alert(1)</script>')
        self.assertNotContains(self.client.get(news.get_absolute_url()), '<script>')


class NewsAdminTests(TestCase):
    def setUp(self):
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        override = override_settings(MEDIA_ROOT=media.name)
        override.enable()
        self.addCleanup(override.disable)

        self.category = Category.objects.create(name='Герои', slug='heroes')
        self.client.force_login(get_user_model().objects.create_superuser('test-admin'))

    def add_news(self, filename, content):
        return self.client.post(reverse('admin:news_news_add'), {
            'title': 'Новость', 'slug': 'novost', 'category': self.category.pk,
            'summary': 'Кратко', 'text': '', 'is_published': 'on',
            'published_at_0': '01.12.2026', 'published_at_1': '12:00:00',
            'image': SimpleUploadedFile(filename, content),
        })

    def test_add_news_with_image(self):
        self.assertEqual(self.add_news('a.png', make_png()).status_code, 302)
        self.assertTrue(News.objects.get().image.name.endswith('.png'))

    def test_dangerous_files_are_rejected(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        files = [
            ('a.svg', svg), ('a.png', svg), ('a.html', make_png()),
            ('big.png', make_png() + b'0' * (5 * 1024 * 1024)),
        ]
        for filename, content in files:
            with self.subTest(filename=filename):
                self.assertEqual(self.add_news(filename, content).status_code, 200)
                self.assertFalse(News.objects.exists())

    def test_admin_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('admin:news_news_add'))
        self.assertEqual(response.status_code, 302)

    def test_demo_news_is_repeatable(self):
        for _ in range(2):
            call_command('load_demo_news', stdout=StringIO())
        self.assertEqual(News.objects.count(), 7)
