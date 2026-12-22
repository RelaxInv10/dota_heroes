from django.shortcuts import get_object_or_404, redirect, render

from .forms import HeroFilterForm
from .models import Hero


def heroes(request):
    form = HeroFilterForm(request.GET)
    hero_list = form.filter(
        Hero.objects
        .filter(is_published=True)
        .select_related('attribute')
        .prefetch_related('positions')
    )

    context = {
        'hero_list': hero_list,
        'form': form,
        'active': form.cleaned_data,
        'is_filtered': any(form.cleaned_data.values()),
    }

    return render(request, 'description/heroes.html', context)


def hero_detail(request, slug):
    hero = get_object_or_404(
        Hero.objects
        .select_related('attribute')
        .prefetch_related('positions', 'abilities')
        .filter(is_published=True),
        slug=slug,
    )

    return render(request, 'description/hero_detail.html', {'hero': hero})


def old_hero_detail(request, pk):
    """Старые ссылки вида /description/heroes/1/ ведут на новый адрес."""
    hero = get_object_or_404(Hero, pk=pk, is_published=True)
    return redirect(hero, permanent=True)
