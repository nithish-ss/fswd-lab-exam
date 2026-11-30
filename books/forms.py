from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Book, Inquiry, Profile
from .validators import clean_isbn, validate_image_file

User = get_user_model()
IMAGE_ATTRS = {"accept": ".jpg,.jpeg,.png,.webp", "data-image-input": "1"}


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title", "author", "isbn", "edition", "copy_count", "availability_status", "description", "cover"]
        widgets = {
            "title": forms.TextInput(attrs={"minlength": 2}),
            "author": forms.TextInput(attrs={"minlength": 2}),
            "isbn": forms.TextInput(attrs={"placeholder": "978-0-13-235088-4", "pattern": r"[0-9Xx\s\-]{10,20}",
                                           "title": "10 or 13 characters; digits, hyphens and a final X are allowed",
                                           "data-isbn": "1"}),
            "edition": forms.NumberInput(attrs={"min": 1, "max": 50}),
            "copy_count": forms.NumberInput(attrs={"min": 1, "max": 100}),
            "description": forms.Textarea(attrs={"rows": 5}),
            "cover": forms.FileInput(attrs=IMAGE_ATTRS),
        }
        labels = {"cover": "Cover image (optional)"}
        help_texts = {"cover": "JPG, PNG or WEBP, up to 2 MB. Without a cover we draw a book spine for you."}
        error_messages = {
            "title": {"required": "Please enter the book title."},
            "author": {"required": "Please enter the author's name."},
            "isbn": {"required": "Please enter the ISBN."},
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Title cannot be empty.")
        return title

    def clean_author(self):
        author = self.cleaned_data["author"].strip()
        if not author:
            raise forms.ValidationError("Author cannot be empty.")
        return author

    def clean_isbn(self):
        return clean_isbn(self.cleaned_data["isbn"])  # then the model's validate_isbn runs on the cleaned value

    def clean_availability_status(self):
        status = self.cleaned_data["availability_status"]
        if status not in dict(Book.STATUS_CHOICES):
            raise forms.ValidationError("Choose Available, Reserved or Borrowed.")
        return status

    def save(self, commit=True):
        old_cover = None
        if self.instance.pk and "cover" in self.changed_data:
            old_cover = Book.objects.get(pk=self.instance.pk).cover
        book = super().save(commit=commit)
        if commit and old_cover and old_cover.name != (book.cover.name if book.cover else None):
            old_cover.delete(save=False)
        return book


class InquiryForm(forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ["requester_name", "email", "message"]
        widgets = {
            "requester_name": forms.TextInput(attrs={"minlength": 2}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "message": forms.Textarea(attrs={"rows": 5, "minlength": 10,
                                             "placeholder": "Hi! I'd love to borrow this book. I can collect it from..."}),
        }
        labels = {"requester_name": "Your name", "email": "Your email"}
        error_messages = {
            "requester_name": {"required": "Please tell the owner who you are."},
            "email": {"required": "Please enter your email.", "invalid": "Enter a valid email address, e.g. name@example.com."},
            "message": {"required": "Please write a short message."},
        }

    def clean_requester_name(self):
        name = self.cleaned_data["requester_name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Your message is too short - please write at least 10 characters.")
        return message


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    avatar = forms.ImageField(
        required=False, label="Avatar (optional)", validators=[validate_image_file],
        widget=forms.FileInput(attrs=IMAGE_ATTRS), help_text="JPG, PNG or WEBP, up to 2 MB.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.save()
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            profile = user.book_profile  # created by the post_save signal
            profile.avatar = avatar
            profile.save()
        return user


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["avatar", "residence", "bio"]
        widgets = {
            "avatar": forms.FileInput(attrs=IMAGE_ATTRS),
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        }
        help_texts = {"avatar": "JPG, PNG or WEBP, up to 2 MB. Uploading a new image replaces the current one."}

    def save(self, commit=True):
        old_avatar = None
        if self.instance.pk and "avatar" in self.changed_data:
            old_avatar = Profile.objects.get(pk=self.instance.pk).avatar
        profile = super().save(commit=commit)
        if commit and old_avatar and old_avatar.name != (profile.avatar.name if profile.avatar else None):
            old_avatar.delete(save=False)
        return profile
