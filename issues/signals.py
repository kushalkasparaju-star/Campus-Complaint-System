from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver

from notifications.models import Notification

from .models import Issue, StatusHistory


def _department_for_category(category: str) -> str:
    if category in ["Water", "Cleanliness"]:
        return "Housekeeping"
    if category in ["Electrical", "Internet"]:
        return "IT/Maintenance"
    if category in ["Classroom", "Safety"]:
        return "Administration"
    return "General Support"


def _notify_users(users, message, issue):
    for user in users:
        Notification.objects.create(recipient=user, message=message, issue=issue)
        if user.email:
            send_mail(
                subject="CampusFixIt Notification",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )


@receiver(post_save, sender=Issue)
def handle_issue_created(sender, instance, created, **kwargs):
    if created:
        department = _department_for_category(instance.category)
        staff_admins = instance.created_by.__class__.objects.filter(
            role__in=["admin", "staff"],
            department__iexact=department,
        )
        message = f"New issue created: {instance.title} ({instance.category}) routed to {department}."
        _notify_users(staff_admins, message, instance)
        Notification.objects.create(
            recipient=instance.created_by,
            issue=instance,
            message=f"Your issue #{instance.pk} was created successfully.",
        )


@receiver(post_save, sender=StatusHistory)
def handle_status_history_created(sender, instance, created, **kwargs):
    if not created:
        return
    issue = instance.issue
    message = f"Issue #{issue.pk} status changed from {instance.old_status} to {instance.new_status}."
    Notification.objects.create(recipient=issue.created_by, message=message, issue=issue)
    if issue.created_by.email:
        send_mail(
            subject="CampusFixIt Issue Status Updated",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[issue.created_by.email],
            fail_silently=True,
        )
