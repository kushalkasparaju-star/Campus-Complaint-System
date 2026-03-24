from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notifications_list_view(request):
    notifications = Notification.objects.filter(recipient=request.user)
    return render(request, "notifications/list.html", {"notifications": notifications})


@login_required
@require_POST
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    html = render_to_string("notifications/partials/notification_item.html", {"notification": notification}, request=request)
    return HttpResponse(html)


@login_required
def unread_badge_partial(request):
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return render(request, "notifications/partials/unread_badge.html", {"unread_count": count})
