from django.contrib import admin

from .models import Book, Inquiry, Profile


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "edition", "copy_count", "availability_status", "owner", "created_at")
    list_filter = ("availability_status", "created_at", "edition")
    search_fields = ("title", "author", "isbn", "owner__username")
    list_editable = ("availability_status",)
    date_hierarchy = "created_at"
    autocomplete_fields = ("owner",)
    readonly_fields = ("created_at",)


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("book", "requester_name", "email", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("book__title", "requester_name", "email", "message")
    list_editable = ("is_resolved",)
    readonly_fields = ("created_at",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "residence", "has_avatar")
    search_fields = ("user__username", "user__email", "residence")
    list_filter = ("residence",)

    @admin.display(boolean=True, description="Avatar")
    def has_avatar(self, obj):
        return bool(obj.avatar)
