import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from issues.models import Issue, StatusHistory

User = get_user_model()


class Command(BaseCommand):
    help = "Seed sample users and issues."

    def handle(self, *args, **options):
        admin_user, _ = User.objects.get_or_create(
            username="admin@college.edu",
            defaults={
                "email": "admin@college.edu",
                "role": "admin",
                "department": "Administration",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.set_password("admin123")
        admin_user.save()

        students = []
        for i in range(1, 6):
            email = f"student{i}@college.edu"
            student, _ = User.objects.get_or_create(
                username=email,
                defaults={
                    "email": email,
                    "first_name": f"Student{i}",
                    "role": "student",
                    "department": "CSE",
                    "college_id": f"C{i:04d}",
                },
            )
            student.set_password("student123")
            student.save()
            students.append(student)

        categories = [c[0] for c in Issue.CATEGORY_CHOICES]
        statuses = [s[0] for s in Issue.STATUS_CHOICES]
        priorities = [p[0] for p in Issue.PRIORITY_CHOICES]
        existing_sample_count = Issue.objects.filter(title__startswith="Sample Issue ").count()
        target_sample_count = 5
        for i in range(existing_sample_count + 1, target_sample_count + 1):
            issue = Issue.objects.create(
                title=f"Sample Issue {i}",
                description=f"This is sample issue description {i}.",
                category=random.choice(categories),
                block_or_room=f"Block {random.choice(['A', 'B', 'C'])}, Room {random.randint(100, 409)}",
                status=random.choice(statuses),
                priority=random.choice(priorities),
                created_by=random.choice(students),
            )
            if issue.status != "Open":
                StatusHistory.objects.create(
                    issue=issue,
                    changed_by=admin_user,
                    old_status="Open",
                    new_status=issue.status,
                    note="Seeded status progression",
                )
        self.stdout.write(self.style.SUCCESS("Seed data ensured successfully (max 5 sample issues)."))
