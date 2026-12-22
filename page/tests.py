from django.test import TestCase


class PagesTests(TestCase):
    def test_pages_open(self):
        for url in ('/', '/about/', '/heroes/', '/news/'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_custom_404(self):
        self.assertContains(
            self.client.get('/nothing/'), 'Страница не найдена', status_code=404)

    def test_current_page_is_highlighted(self):
        self.assertContains(
            self.client.get('/about/'), '<a href="/about/" class="active">О проекте</a>', html=True)
