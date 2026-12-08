# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("home/", views.HomeView.as_view(), name="home"),
    path("stats/visit/", views.SiteVisitView.as_view(), name="site-visit"),
]
