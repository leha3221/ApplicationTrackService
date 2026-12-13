from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from applications.models import Request

from .models import User


class OwnedRequestInline(admin.TabularInline):
    model = Request
    fk_name = "owner"
    fields = ("employee", "category", "status", "date")
    extra = 0
    show_change_link = True


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("display_name",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("display_name", "email")}),
    )
    list_display = UserAdmin.list_display + ("display_name",)
    inlines = (OwnedRequestInline,)
