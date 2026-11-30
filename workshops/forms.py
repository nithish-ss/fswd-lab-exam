from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Profile, Workshop, WorkshopProposal
from .validators import validate_image_file

User = get_user_model()

DT_FORMAT = "%Y-%m-%dT%H:%M"


class DateTimeLocalInput(forms.DateTimeInput):
    """Renders <input type="datetime-local"> (browser date picker)."""

    input_type = "datetime-local"

    def __init__(self, **kwargs):
        kwargs.setdefault("format", DT_FORMAT)
        super().__init__(**kwargs)


def _datetime_field(label):
    return forms.DateTimeField(
        label=label,
        widget=DateTimeLocalInput(),
        input_formats=[DT_FORMAT, "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S"],
        error_messages={"invalid": "Enter a valid date and time.", "required": "Please choose a date and time."},
    )


class _SessionFieldsMixin:
    """Shared client-side attributes and rules for workshops and proposals."""

    date_field = "session_date"

    def _init_widgets(self):
        now_local = timezone.localtime().strftime(DT_FORMAT)
        self.fields[self.date_field].widget.attrs["min"] = now_local
        self.fields["seat_limit"].widget.attrs.update({"min": 1, "max": 1000})
        self.fields["duration_minutes"].widget.attrs.update({"min": 15, "max": 480, "step": 5})
        for name in ("title", "speaker_name", "venue"):
            self.fields[name].widget.attrs["minlength"] = 3
        self.fields["description"].widget.attrs.update({"rows": 6, "minlength": 20})

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 5:
            raise forms.ValidationError("Title must be at least 5 characters long.")
        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 20:
            raise forms.ValidationError("Please write at least 20 characters so participants know what to expect.")
        return description


class WorkshopForm(_SessionFieldsMixin, forms.ModelForm):
    session_date = _datetime_field("Session date & time")

    class Meta:
        model = Workshop
        fields = ["title", "speaker_name", "session_date", "venue", "seat_limit", "duration_minutes", "level", "description"]
        labels = {"speaker_name": "Speaker name", "seat_limit": "Seat limit", "duration_minutes": "Duration (minutes)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_widgets()

    def clean_session_date(self):
        date = self.cleaned_data["session_date"]
        # New workshops (or a changed date) must be in the future; editing other fields of a
        # past workshop must not be blocked.
        if (not self.instance.pk or "session_date" in self.changed_data) and date <= timezone.now():
            raise forms.ValidationError("The session date must be in the future.")
        return date


class WorkshopProposalForm(_SessionFieldsMixin, forms.ModelForm):
    date_field = "proposed_date"
    proposed_date = _datetime_field("Proposed session date & time")

    class Meta:
        model = WorkshopProposal
        fields = [
            "title", "speaker_name", "contact_email", "proposed_date", "venue",
            "seat_limit", "duration_minutes", "level", "description",
        ]
        labels = {"title": "Proposed workshop title", "speaker_name": "Speaker name", "seat_limit": "Seat limit",
                  "duration_minutes": "Duration (minutes)"}
        error_messages = {"contact_email": {"invalid": "Enter a valid email address, e.g. name@university.edu."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_widgets()
        self.fields["contact_email"].widget.attrs["placeholder"] = "speaker@university.edu"

    def clean_proposed_date(self):
        date = self.cleaned_data["proposed_date"]
        if date <= timezone.now():
            raise forms.ValidationError("The proposed session date must be in the future.")
        return date


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="We use this for workshop notices.")
    photo = forms.ImageField(
        required=False,
        label="Profile photo (optional)",
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp", "data-image-input": "1"}),
        help_text="JPG, PNG or WEBP, up to 2 MB.",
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
        photo = self.cleaned_data.get("photo")
        if photo:
            profile = user.workshop_profile  # created by the post_save signal
            profile.photo = photo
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
        fields = ["photo", "department", "bio"]
        widgets = {
            "photo": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp", "data-image-input": "1"}),
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        }
        labels = {"photo": "Profile photo"}
        help_texts = {"photo": "JPG, PNG or WEBP, up to 2 MB. Uploading a new photo replaces the current one."}

    def save(self, commit=True):
        old_photo = None
        if self.instance.pk and "photo" in self.changed_data:
            old_photo = Profile.objects.get(pk=self.instance.pk).photo  # value currently stored in the DB
        profile = super().save(commit=commit)
        if commit and old_photo and old_photo.name != (profile.photo.name if profile.photo else None):
            old_photo.delete(save=False)  # remove the replaced file from disk
        return profile
