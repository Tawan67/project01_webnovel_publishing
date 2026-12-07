from django.contrib import admin

from .models import Novel, RelatedLink, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "created_at"]
    prepopulated_fields = {"slug": ["name"]}


class RelatedLinkInline(admin.TabularInline):
    model = RelatedLink
    extra = 0


@admin.register(Novel)
class NovelAdmin(admin.ModelAdmin):
    list_display = ["title", "writer", "type", "status", "state", "created_at"]
    list_filter = ["type", "status", "state", "rating"]
    search_fields = ["title", "author_name"]
    inlines = [RelatedLinkInline]
