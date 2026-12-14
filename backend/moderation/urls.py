# Routes for this app. Included under /api/v1/ by api/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("admin/novels/<int:pk>/ban/", views.AdminNovelBanView.as_view(), name="admin-novel-ban"),
    path("admin/novels/<int:pk>/unban/", views.AdminNovelUnbanView.as_view(), name="admin-novel-unban"),
    path("admin/novels/<int:pk>/", views.AdminNovelDeleteView.as_view(), name="admin-novel-delete"),
    path("admin/chapters/<int:pk>/ban/", views.AdminChapterBanView.as_view(), name="admin-chapter-ban"),
    path("admin/chapters/<int:pk>/unban/", views.AdminChapterUnbanView.as_view(), name="admin-chapter-unban"),
    path("admin/chapters/<int:pk>/", views.AdminChapterDeleteView.as_view(), name="admin-chapter-delete"),
    path("admin/users/", views.AdminUserListView.as_view(), name="admin-users"),
    path("admin/bans/", views.BanListCreateView.as_view(), name="admin-bans"),
    path("admin/bans/<int:pk>/lift/", views.BanLiftView.as_view(), name="admin-ban-lift"),
    path("admin/reports/", views.AdminReportListView.as_view(), name="admin-reports"),
    path("admin/reports/<int:pk>/resolve/", views.AdminReportResolveView.as_view(), name="admin-report-resolve"),
    path("admin/banned-content/", views.AdminBannedContentView.as_view(), name="admin-banned-content"),
    path("reports/", views.ReportCreateView.as_view(), name="reports"),
]
