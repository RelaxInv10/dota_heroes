from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = 'description'

urlpatterns = [
    path('heroes/', views.heroes, name='heroes'),
    path('heroes/<slug:slug>/', views.hero_detail, name='hero_detail'),

    # Старые адреса
    path(
        'description/heroes/',
        RedirectView.as_view(pattern_name='description:heroes', permanent=True),
    ),
    path('description/heroes/<int:pk>/', views.old_hero_detail),
]
