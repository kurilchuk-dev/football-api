from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Vote


@admin.register(Vote)
class VoteAdmin(ModelAdmin):
    """The votes are read-only: they are the result of the poll, not content to edit."""

    list_display = ("team", "created_at")
    list_filter = ("team",)
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
