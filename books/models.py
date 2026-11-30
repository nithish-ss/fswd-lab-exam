from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from .validators import clean_isbn, validate_image_file, validate_isbn


class Book(models.Model):
    AVAILABLE, RESERVED, BORROWED = "available", "reserved", "borrowed"
    STATUS_CHOICES = [
        (AVAILABLE, "Available"),
        (RESERVED, "Reserved"),
        (BORROWED, "Borrowed"),
    ]

    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    isbn = models.CharField("ISBN", max_length=20, validators=[validate_isbn],
                            help_text="ISBN-10 or ISBN-13. Hyphens are fine, e.g. 978-0-13-235088-4.")
    edition = models.PositiveIntegerField(default=1, validators=[
        MinValueValidator(1, message="Edition must be a positive number (1 or more)."),
        MaxValueValidator(50, message="Edition cannot be higher than 50."),
    ])
    copy_count = models.PositiveIntegerField("number of copies", default=1, validators=[
        MinValueValidator(1, message="You must offer at least 1 copy."),
        MaxValueValidator(100, message="Copy count cannot exceed 100."),
    ])
    availability_status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=AVAILABLE)
    description = models.TextField(blank=True)
    cover = models.ImageField(upload_to="books/covers/", blank=True, null=True, validators=[validate_image_file])
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.title} by {self.author}"

    def save(self, *args, **kwargs):
        self.isbn = clean_isbn(self.isbn)  # store without separators
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("books:book_detail", args=[self.pk])

    @property
    def is_available(self):
        return self.availability_status == self.AVAILABLE

    @property
    def cover_hue(self):
        """Stable colour for the fallback cover, derived from the title."""
        return sum(ord(c) for c in self.title) * 7 % 360


class Inquiry(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="inquiries")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="inquiries_sent")
    requester_name = models.CharField("your name", max_length=100)
    email = models.EmailField("your email")
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "inquiries"

    def __str__(self):
        return f"{self.requester_name} -> {self.book.title}"


class Profile(models.Model):
    # related_name is "book_profile" (NOT "profile") because the workshops app also gives User a profile.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_profile")
    avatar = models.ImageField(upload_to="books/avatars/", blank=True, null=True, validators=[validate_image_file])
    residence = models.CharField("block / flat", max_length=100, blank=True)
    bio = models.TextField(max_length=300, blank=True)

    class Meta:
        verbose_name = "book exchange profile"
        verbose_name_plural = "book exchange profiles"

    def __str__(self):
        return f"Book exchange profile of {self.user.username}"
