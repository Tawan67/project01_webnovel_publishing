# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("novels/", views.NovelListCreateView.as_view(), name="novel-list"),
    path("novels/<int:pk>/", views.NovelDetailView.as_view(), name="novel-detail"),
    path("novels/<int:pk>/cover/", views.NovelCoverView.as_view(), name="novel-cover"),
    path("novels/<int:pk>/tags/", views.NovelTagsView.as_view(), name="novel-tags"),
    path("novels/<int:pk>/restore/", views.NovelRestoreView.as_view(), name="novel-restore"),
    path("tags/", views.TagListView.as_view(), name="tags"),
    path("admin/tags/", views.AdminTagCreateView.as_view(), name="admin-tags"),
    path("admin/tags/<int:pk>/", views.AdminTagDeleteView.as_view(), name="admin-tag-delete"),
    path("me/novels/", views.MyNovelListView.as_view(), name="my-novels"),
]
