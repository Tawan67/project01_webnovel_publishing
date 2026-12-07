from django.urls import include, path

from . import views

handler404 = "api.views.not_found"
handler500 = "api.views.server_error"

urlpatterns = [
    path("api/v1/", include("api.urls")),
    path("api/v1/_test/validation/", views.ValidationView.as_view()),
    path("api/v1/_test/signed-in/", views.SignedInOnlyView.as_view()),
    path("api/v1/_test/forbidden/", views.ForbiddenView.as_view()),
    path("api/v1/_test/missing/", views.MissingView.as_view()),
    path("api/v1/_test/conflict/", views.ConflictView.as_view()),
    path("api/v1/_test/users/", views.UserListView.as_view()),
    path("api/v1/_test/users/<int:pk>/", views.UserDetailView.as_view()),
    path("api/v1/_test/crash/", views.CrashView.as_view()),
]
