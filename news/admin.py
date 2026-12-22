from django.contrib import admin

from .models import Category, News


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'published_at', 'is_published', 'is_featured')
    list_editable = ('is_published', 'is_featured')
    list_filter = ('is_published', 'category')
    list_select_related = ('category',)
    search_fields = ('title', 'summary')
    date_hierarchy = 'published_at'
    prepopulated_fields = {'slug': ('title',)}
