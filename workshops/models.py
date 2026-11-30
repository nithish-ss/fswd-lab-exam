from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .validators import validate_image_file

LEVEL_CHOICES = [
    ("beginner", "Beginner"),
    ("intermediate", "Intermediate"),
    ("advanced", "Advanced"),
]

seat_validators = [
    MinValueValidator(1, message="Seat limit must be a positive number (at least 1)."),
    MaxValueValidator(1000, message="Seat limit cannot exceed 1000."),
]
duration_validators = [
    MinValueValidator(15, message="Duration must be at least 15 minutes."),
    MaxValueValidator(480, message="Duration cannot exceed 480 minutes (8 hours)."),
]


class Workshop(models.Model):
    title = models.CharField(max_length=150)
    speaker_name = models.CharField(max_length=100)
    session_date = models.DateTimeField(help_text="Date and start time of the session.")
    venue = models.CharField(max_length=150)
    seat_limit = models.PositiveIntegerField(validators=seat_validators, help_text="Maximum number of participants.")
    duration_minutes = models.PositiveIntegerField(
        default=90, validators=duration_validators, help_text="Length of the session in minutes (15-480)."
    )
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES, default="beginner")
    description = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workshops")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session_date"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("workshops:workshop_detail", args=[self.pk])

    @property
    def is_upcoming(self):
        return self.session_date >= timezone.now()

    @property
    def end_time(self):
        return self.session_date + timedelta(minutes=self.duration_minutes)


class WorkshopProposal(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    title = models.CharField("proposed workshop title", max_length=150)
    speaker_name = models.CharField(max_length=100)
    contact_email = models.EmailField("speaker / contact email")
    proposed_date = models.DateTimeField("proposed session date")
    venue = models.CharField(max_length=150)
    seat_limit = models.PositiveIntegerField(validators=seat_validators)
    duration_minutes = models.PositiveIntegerField(default=90, validators=duration_validators)
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES, default="beginner")
    description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="proposals")
    submitted_at = models.DateTimeField("submission date", auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class Profile(models.Model):
    # related_name is "workshop_profile" (NOT "profile") because the books app also gives User a profile.
    # Two reverse accessors with the same name on User would be a Django system-check error (fields.E304).
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workshop_profile")
    photo = models.ImageField(upload_to="workshops/profile_photos/", blank=True, null=True, validators=[validate_image_file])
    department = models.CharField(max_length=100, blank=True)
    bio = models.TextField(max_length=300, blank=True)

    class Meta:
        verbose_name = "workshop portal profile"
        verbose_name_plural = "workshop portal profiles"

    def __str__(self):
        return f"Workshop profile of {self.user.username}"
