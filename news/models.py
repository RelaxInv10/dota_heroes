from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

MAX_IMAGE_SIZE_MB = 5


def validate_image_size(image):
    if image.size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ValidationError(f'Картинка должна быть не больше {MAX_IMAGE_SIZE_MB} МБ.')


class Category(models.Model):
    name = models.CharField('Название', max_length=50, unique=True)
    slug = models.SlugField('Адрес', unique=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def __str__(self):
        return self.name


class PublishedManager(models.Manager):
    """Новости, которые уже можно показывать посетителям."""

    def get_queryset(self):
        return (
            super().get_queryset()
            .filter(is_published=True, published_at__lte=timezone.now())
            .select_related('category')
        )


class News(models.Model):
    title = models.CharField('Заголовок', max_length=200)
    slug = models.SlugField('Адрес страницы', max_length=200, unique=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='news',
        verbose_name='Категория',
    )
    image = models.ImageField(
        'Картинка',
        upload_to='news/%Y/%m/',
        blank=True,
        validators=[
            FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']),
            validate_image_size,
        ],
        help_text=f'JPG, PNG или WebP, до {MAX_IMAGE_SIZE_MB} МБ.',
    )
    summary = models.TextField('Краткое описание', max_length=500)
    text = models.TextField('Полный текст', blank=True)
    published_at = models.DateTimeField(
        'Дата публикации',
        default=timezone.now,
        help_text='Новость с будущей датой появится на сайте в это время.',
    )
    is_published = models.BooleanField('Опубликована', default=True)
    is_featured = models.BooleanField(
        'Главная новость',
        default=False,
        help_text='Показывается крупно вверху. Если таких несколько, берётся самая свежая.',
    )

    objects = models.Manager()
    published = PublishedManager()

    class Meta:
        verbose_name = 'Новость'
        verbose_name_plural = 'Новости'
        ordering = ['-published_at', '-pk']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('news:detail', kwargs={'slug': self.slug})
