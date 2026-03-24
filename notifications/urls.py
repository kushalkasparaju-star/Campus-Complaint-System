from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("notifications/", views.notifications_list_view, name="list"),
    path("notifications/mark-read/<int:pk>/", views.mark_notification_read, name="mark_read"),
    path("notifications/unread-badge/", views.unread_badge_partial, name="unread_badge"),
]
