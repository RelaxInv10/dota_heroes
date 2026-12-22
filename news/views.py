from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Category, News

NEWS_PER_PAGE = 10


def news_list(request, category_slug=None):
    news = News.published.all()
    category = None
    featured = None

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        news = news.filter(category=category)
    else:
        featured = news.filter(is_featured=True).first()
        if featured:
            news = news.exclude(pk=featured.pk)

    context = {
        'page_obj': Paginator(news, NEWS_PER_PAGE).get_page(request.GET.get('page')),
        'featured': featured,
        'category': category,
        'categories': Category.objects.filter(news__in=News.published.all()).distinct(),
    }

    return render(request, 'news/news_list.html', context)


def news_detail(request, slug):
    news = get_object_or_404(News.published, slug=slug)
    latest_news = News.published.exclude(pk=news.pk)[:3]

    return render(
        request,
        'news/news_detail.html',
        {'news': news, 'latest_news': latest_news},
    )
