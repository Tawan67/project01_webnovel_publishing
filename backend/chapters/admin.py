from django.contrib import admin

from .models import Chapter


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ["title", "novel", "position", "status", "state", "published_at"]
    list_filter = ["status", "state"]
    search_fields = ["title", "novel__title"]
