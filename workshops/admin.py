from django.contrib import admin, messages

from .models import Profile, Workshop, WorkshopProposal


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "session_date", "venue", "seat_limit", "duration_minutes", "level", "created_by")
    list_filter = ("level", "venue", "session_date")
    search_fields = ("title", "speaker_name", "venue", "description")
    date_hierarchy = "session_date"
    autocomplete_fields = ("created_by",)
    readonly_fields = ("created_at",)


@admin.register(WorkshopProposal)
class WorkshopProposalAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "proposed_date", "venue", "seat_limit", "status", "submitted_by", "submitted_at")
    list_filter = ("status", "level", "proposed_date")
    search_fields = ("title", "speaker_name", "contact_email", "submitted_by__username")
    readonly_fields = ("submitted_at",)
    actions = ["approve_and_publish", "reject"]

    @admin.action(description="Approve selected proposals and publish them as workshops")
    def approve_and_publish(self, request, queryset):
        count = 0
        for proposal in queryset.filter(status="pending"):
            Workshop.objects.create(
                title=proposal.title, speaker_name=proposal.speaker_name, session_date=proposal.proposed_date,
                venue=proposal.venue, seat_limit=proposal.seat_limit, duration_minutes=proposal.duration_minutes,
                level=proposal.level, description=proposal.description, created_by=proposal.submitted_by,
            )
            proposal.status = "approved"
            proposal.save(update_fields=["status"])
            count += 1
        self.message_user(request, f"{count} proposal(s) approved and published.", messages.SUCCESS)

    @admin.action(description="Reject selected proposals")
    def reject(self, request, queryset):
        updated = queryset.filter(status="pending").update(status="rejected")
        self.message_user(request, f"{updated} proposal(s) rejected.", messages.SUCCESS)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "has_photo")
    search_fields = ("user__username", "user__email", "department")
    list_filter = ("department",)

    @admin.display(boolean=True, description="Photo")
    def has_photo(self, obj):
        return bool(obj.photo)
