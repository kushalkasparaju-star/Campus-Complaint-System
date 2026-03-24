from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.db.models import Count
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden
import logging
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView, TemplateView
from django.utils import timezone

from .forms import AdminIssueUpdateForm, CommentForm, IssueForm
from .models import Issue, IssueAuditLog, SavedFilter, StatusHistory
from notifications.models import Notification

logger = logging.getLogger(__name__)


def _is_valid_status_transition(old_status, new_status):
    allowed = {
        "Open": {"Open", "In Progress"},
        "In Progress": {"In Progress", "Resolved"},
        "Resolved": {"Resolved"},
    }
    return new_status in allowed.get(old_status, {old_status})


class IssueListView(LoginRequiredMixin, ListView):
    model = Issue
    template_name = "issues/home.html"
    context_object_name = "issues"
    paginate_by = 10

    def get_queryset(self):
        qs = (
            Issue.objects.select_related("created_by", "assigned_to")
            .annotate(upvote_count=Count("upvotes"))
            .filter(created_by__role="student")
        )
        category = self.request.GET.get("category")
        status = self.request.GET.get("status")
        priority = self.request.GET.get("priority")
        q = self.request.GET.get("q")
        newly_added = self.request.GET.get("newly_added")
        if category:
            qs = qs.filter(category=category)
        if status:
            qs = qs.filter(status=status)
        if priority:
            qs = qs.filter(priority=priority)
        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(description__icontains=q) | Q(block_or_room__icontains=q)
            )
        if newly_added == "1":
            qs = qs.filter(created_at__gte=timezone.now() - timedelta(hours=24))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_params"] = params.urlencode()
        context["recent_cutoff"] = timezone.now() - timedelta(hours=24)
        context["saved_filters"] = SavedFilter.objects.filter(user=self.request.user)[:10]
        return context


@login_required
def submit_issue_view(request):
    form = IssueForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        issue = form.save(commit=False)
        issue.created_by = request.user
        issue.save()
        messages.success(request, "Issue submitted successfully.")
        return redirect("issues:issue_detail", pk=issue.pk)
    return render(request, "issues/submit_issue.html", {"form": form})


class MyIssuesView(LoginRequiredMixin, ListView):
    template_name = "issues/my_issues.html"
    context_object_name = "issues"
    paginate_by = 10

    def get_queryset(self):
        return Issue.objects.filter(created_by=self.request.user).select_related("assigned_to")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_params"] = params.urlencode()
        return context


class IssueDetailView(LoginRequiredMixin, DetailView):
    model = Issue
    template_name = "issues/issue_detail.html"
    context_object_name = "issue"

    def dispatch(self, request, *args, **kwargs):
        issue = self.get_object()
        if request.user.role == "student" and issue.created_by_id != request.user.id:
            return HttpResponseForbidden("Students can only view their own issues.")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comment_form"] = CommentForm()
        return context


@login_required
@require_POST
def add_comment_view(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.issue = issue
        comment.user = request.user
        comment.save()
        messages.success(request, "Comment added.")
    return redirect("issues:issue_detail", pk=pk)


@login_required
@require_POST
def toggle_upvote_view(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    if request.user in issue.upvotes.all():
        issue.upvotes.remove(request.user)
    else:
        issue.upvotes.add(request.user)
    html = render_to_string("issues/partials/upvote_button.html", {"issue": issue, "user": request.user}, request=request)
    return HttpResponse(html)


class StaffAdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role in ["admin", "staff"]


class AdminDashboardView(LoginRequiredMixin, StaffAdminRequiredMixin, TemplateView):
    template_name = "issues/admin_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        issues_qs = Issue.objects.select_related("created_by", "assigned_to")
        status = self.request.GET.get("status")
        priority = self.request.GET.get("priority")
        department = self.request.GET.get("department")
        q = self.request.GET.get("q")
        newly_added = self.request.GET.get("newly_added")
        only_completed = self.request.GET.get("completed")
        overdue = self.request.GET.get("overdue")
        if status:
            issues_qs = issues_qs.filter(status=status)
        if priority:
            issues_qs = issues_qs.filter(priority=priority)
        if department:
            issues_qs = issues_qs.filter(assigned_to__department__icontains=department)
        if q:
            issues_qs = issues_qs.filter(
                Q(title__icontains=q) | Q(description__icontains=q) | Q(block_or_room__icontains=q)
            )
        if newly_added == "1":
            issues_qs = issues_qs.filter(created_at__gte=timezone.now() - timedelta(hours=24))
        if only_completed == "1":
            issues_qs = issues_qs.filter(status="Resolved")
        elif not status:
            # Default admin table shows remaining (non-resolved) issues.
            issues_qs = issues_qs.exclude(status="Resolved")
        if overdue == "1":
            issues_qs = issues_qs.exclude(status="Resolved").filter(created_at__lt=timezone.now() - timedelta(hours=48))
        paginator = Paginator(issues_qs, 10)
        context["issues_page"] = paginator.get_page(self.request.GET.get("page"))
        context["completed_issues"] = Issue.objects.filter(status="Resolved").select_related("created_by", "assigned_to")[:10]
        context["remaining_count"] = Issue.objects.exclude(status="Resolved").count()
        context["staff_users"] = self.request.user.__class__.objects.filter(role__in=["admin", "staff"])
        context["status_choices"] = Issue.STATUS_CHOICES
        context["priority_choices"] = Issue.PRIORITY_CHOICES
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_params"] = params.urlencode()
        context["saved_filters"] = SavedFilter.objects.filter(user=self.request.user)[:10]
        return context


@login_required
@require_POST
def admin_inline_update_view(request, pk):
    if request.user.role not in ["admin", "staff"]:
        return HttpResponseForbidden("Not allowed")
    issue = get_object_or_404(Issue, pk=pk)
    old_status = issue.status
    old_priority = issue.priority
    old_assigned_to_id = issue.assigned_to_id
    form = AdminIssueUpdateForm(request.POST, instance=issue)
    if form.is_valid():
        updated_issue = form.save()
        if old_status != updated_issue.status:
            if not _is_valid_status_transition(old_status, updated_issue.status):
                attempted_status = updated_issue.status
                updated_issue.status = old_status
                updated_issue.save(update_fields=["status", "updated_at"])
                messages.error(request, f"Invalid status flow: {old_status} -> {attempted_status}")
            else:
                StatusHistory.objects.create(
                    issue=updated_issue,
                    changed_by=request.user,
                    old_status=old_status,
                    new_status=updated_issue.status,
                    note="Updated from admin dashboard",
                )
                messages.success(request, "Issue updated successfully.")
                IssueAuditLog.objects.create(
                    issue=updated_issue,
                    changed_by=request.user,
                    field_name="status",
                    old_value=old_status,
                    new_value=updated_issue.status,
                )
        if old_priority != updated_issue.priority:
            IssueAuditLog.objects.create(
                issue=updated_issue,
                changed_by=request.user,
                field_name="priority",
                old_value=old_priority,
                new_value=updated_issue.priority,
            )
        if old_assigned_to_id != updated_issue.assigned_to_id:
            messages.info(request, "Staff assignment updated.")
            IssueAuditLog.objects.create(
                issue=updated_issue,
                changed_by=request.user,
                field_name="assigned_to",
                old_value=str(old_assigned_to_id or ""),
                new_value=str(updated_issue.assigned_to_id or ""),
            )
            if updated_issue.assigned_to:
                msg = f"You were assigned issue #{updated_issue.pk}: {updated_issue.title}."
                Notification.objects.create(recipient=updated_issue.assigned_to, issue=updated_issue, message=msg)
                if updated_issue.assigned_to.email:
                    send_mail(
                        subject="CampusFixIt Assignment",
                        message=msg,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[updated_issue.assigned_to.email],
                        fail_silently=True,
                    )
    else:
        logger.warning("Inline update form invalid for issue %s: %s", issue.pk, form.errors.as_json())
        messages.error(request, "Could not update issue. Please check inputs.")
    staff_users = request.user.__class__.objects.filter(role__in=["admin", "staff"])
    html = render_to_string("issues/partials/admin_issue_row.html", {"issue": issue, "staff_users": staff_users}, request=request)
    response = HttpResponse(html)
    # Auto-refresh dashboard sections so resolved items move to Completed immediately.
    response["HX-Refresh"] = "true"
    return response


@login_required
@require_POST
def save_filter_view(request):
    name = (request.POST.get("name") or "").strip()
    query_string = (request.POST.get("query_string") or "").strip()
    if not name or not query_string:
        messages.error(request, "Filter name and query are required.")
        return redirect(request.META.get("HTTP_REFERER", "issues:home"))
    SavedFilter.objects.update_or_create(
        user=request.user,
        name=name,
        defaults={"query_string": query_string},
    )
    messages.success(request, "Filter saved.")
    return redirect(request.META.get("HTTP_REFERER", "issues:home"))


@login_required
def apply_saved_filter_view(request, pk):
    saved_filter = get_object_or_404(SavedFilter, pk=pk, user=request.user)
    next_url = request.GET.get("next")
    if next_url in ["admin", "dashboard"]:
        return redirect(f"/admin-dashboard/?{saved_filter.query_string}")
    if next_url in ["home", "issues"]:
        return redirect(f"/?{saved_filter.query_string}")
    referer = request.META.get("HTTP_REFERER", "")
    if "admin-dashboard" in referer:
        return redirect(f"/admin-dashboard/?{saved_filter.query_string}")
    return redirect(f"/?{saved_filter.query_string}")


@login_required
@require_POST
def issue_bulk_status_update(request):
    if request.user.role not in ["admin", "staff"]:
        return HttpResponseForbidden("Not allowed")
    issue_ids = request.POST.getlist("issue_ids[]") or request.POST.getlist("issue_ids")
    new_status = request.POST.get("bulk_status")
    updated_count = 0
    skipped_count = 0
    if issue_ids and new_status in dict(Issue.STATUS_CHOICES):
        for issue in Issue.objects.filter(id__in=issue_ids).select_related("created_by"):
            old = issue.status
            if old != new_status:
                if not _is_valid_status_transition(old, new_status):
                    skipped_count += 1
                    logger.info("Skipped invalid bulk transition for issue %s: %s -> %s", issue.pk, old, new_status)
                    continue
                issue.status = new_status
                issue.save(update_fields=["status", "updated_at"])
                StatusHistory.objects.create(issue=issue, changed_by=request.user, old_status=old, new_status=new_status)
                updated_count += 1
        if updated_count:
            messages.success(request, f"Bulk update complete. {updated_count} issue(s) updated.")
        if skipped_count:
            messages.warning(request, f"{skipped_count} issue(s) skipped due to invalid status flow.")
    else:
        messages.error(request, "Select issues and a valid status.")

    if request.headers.get("HX-Request") == "true":
        issues_qs = Issue.objects.select_related("created_by", "assigned_to").exclude(status="Resolved")
        paginator = Paginator(issues_qs, 10)
        issues_page = paginator.get_page(request.GET.get("page"))
        staff_users = request.user.__class__.objects.filter(role__in=["admin", "staff"])
        html = render_to_string(
            "issues/partials/admin_table_section.html",
            {"issues_page": issues_page, "staff_users": staff_users},
            request=request,
        )
        response = HttpResponse(html)
        response["HX-Refresh"] = "true"
        return response
    return redirect("issues:admin_dashboard")


@login_required
@require_POST
def delete_issue_view(request, pk):
    issue = get_object_or_404(Issue, pk=pk, created_by=request.user)
    if issue.status != "Open":
        messages.error(request, "Only open issues can be deleted.")
        return redirect("issues:issue_detail", pk=pk)
    issue.delete()
    messages.success(request, "Issue deleted.")
    return redirect("issues:my_issues")


@login_required
def category_hint_view(request):
    category = request.GET.get("category", "")
    mapping = {
        "Water": "Housekeeping",
        "Cleanliness": "Housekeeping",
        "Electrical": "IT/Maintenance",
        "Internet": "IT/Maintenance",
        "Classroom": "Administration",
        "Safety": "Administration",
    }
    department = mapping.get(category, "General Support")
    return HttpResponse(f"<small class='text-muted'>Likely routed to: {department}</small>")
