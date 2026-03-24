from django.urls import path

from . import views

app_name = "issues"

urlpatterns = [
    path("", views.IssueListView.as_view(), name="home"),
    path("submit/", views.submit_issue_view, name="submit_issue"),
    path("my-issues/", views.MyIssuesView.as_view(), name="my_issues"),
    path("issue/<int:pk>/", views.IssueDetailView.as_view(), name="issue_detail"),
    path("issue/<int:pk>/comment/", views.add_comment_view, name="issue_comment"),
    path("issue/<int:pk>/upvote/", views.toggle_upvote_view, name="issue_upvote"),
    path("issue/<int:pk>/delete/", views.delete_issue_view, name="issue_delete"),
    path("admin-dashboard/", views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("admin-dashboard/update/<int:pk>/", views.admin_inline_update_view, name="admin_inline_update"),
    path("admin-dashboard/bulk-status/", views.issue_bulk_status_update, name="issue_bulk_status"),
    path("saved-filters/save/", views.save_filter_view, name="save_filter"),
    path("saved-filters/<int:pk>/apply/", views.apply_saved_filter_view, name="apply_saved_filter"),
    path("category-hint/", views.category_hint_view, name="category_hint"),
]
