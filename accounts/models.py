from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    ROLE_STUDENT = "student"
    ROLE_ADMIN = "admin"
    ROLE_STAFF = "staff"
    ROLE_CHOICES = [
        (ROLE_STUDENT, "Student"),
        (ROLE_ADMIN, "Admin"),
        (ROLE_STAFF, "Staff"),
    ]

    college_id = models.CharField(max_length=50, blank=True)
    department = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)

    def clean(self):
        super().clean()
        if self.email:
            allowed_domain = settings.COLLEGE_EMAIL_DOMAIN.lower()
            if not self.email.lower().endswith(f"@{allowed_domain}"):
                raise ValidationError({"email": f"Email must end with @{allowed_domain}."})

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
