from django import forms
from django.contrib.auth import get_user_model

from .models import Issue, IssueComment

User = get_user_model()


class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ["title", "description", "category", "block_or_room", "photo", "priority"]


class AdminIssueUpdateForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ["status", "priority", "assigned_to"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = User.objects.filter(role__in=["admin", "staff"])


class CommentForm(forms.ModelForm):
    class Meta:
        model = IssueComment
        fields = ["content"]
        widgets = {"content": forms.Textarea(attrs={"rows": 3, "placeholder": "Add a comment..."})}
