from django.contrib import admin

from .models import Ability, Attribute, Hero, Position


class AbilityInline(admin.StackedInline):
    model = Ability
    extra = 0


@admin.register(Hero)
class HeroAdmin(admin.ModelAdmin):
    list_display = ('name', 'attribute', 'is_published', 'is_on_main')
    list_editable = ('is_published', 'is_on_main')
    list_filter = ('is_published', 'attribute', 'positions')
    list_select_related = ('attribute',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('positions',)
    inlines = [AbilityInline]
    fieldsets = (
        (None, {
            'fields': (
                'name', 'slug', 'image', 'short_description', 'description',
                'attribute', 'positions', 'is_published', 'is_on_main',
            ),
        }),
        ('Характеристики', {
            'fields': (
                'attack_type',
                ('strength', 'strength_gain'),
                ('agility', 'agility_gain'),
                ('intelligence', 'intelligence_gain'),
                ('health', 'mana', 'armor'),
                ('damage_min', 'damage_max'),
                ('attack_range', 'move_speed'),
            ),
        }),
    )


admin.site.register(Attribute)
admin.site.register(Position)
