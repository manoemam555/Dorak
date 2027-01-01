from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from clinics.models import Clinic

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Clinic", {"fields": ("clinic", "role")}),
    )


admin.site.register(Clinic)