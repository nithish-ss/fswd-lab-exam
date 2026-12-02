import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
import tempfile, shutil

from .models import Profile, Workshop, WorkshopProposal

User = get_user_model()
TMP_MEDIA = tempfile.mkdtemp()


def image_bytes(fmt="PNG", size=(20, 20)):
    buf = io.BytesIO()
    Image.new("RGB", size, "navy").save(buf, fmt)
    return buf.getvalue()


def future(days=3):
    return (timezone.localtime() + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


def workshop_data(**over):
    data = dict(title="Intro to Django", speaker_name="Dr. Rao", session_date=future(), venue="Lab 1",
                seat_limit=30, duration_minutes=90, level="beginner",
                description="A hands-on introduction to Django models and views.")
    data.update(over)
    return data


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class PortalTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@x.edu", "pw12345!x")
        self.bob = User.objects.create_user("bob", "bob@x.edu", "pw12345!x")
        self.staff = User.objects.create_user("staff", "s@x.edu", "pw12345!x", is_staff=True)

    def make(self, owner=None, **kw):
        base = dict(title="W", speaker_name="S", session_date=timezone.now() + timedelta(days=2), venue="V",
                    seat_limit=10, duration_minutes=60, description="d" * 30, created_by=owner or self.alice)
        base.update(kw)
        return Workshop.objects.create(**base)

    def test_non_staff_cannot_create_workshops(self):
        self.client.login(username="alice", password="pw12345!x")

        response = self.client.get(reverse("workshops:workshop_create"))
        self.assertRedirects(
            response,
            reverse("workshops:proposal_create")
        )

        response = self.client.post(
            reverse("workshops:workshop_create"),
            workshop_data()
        )
        self.assertRedirects(
            response,
            reverse("workshops:proposal_create")
        )

        self.assertFalse(Workshop.objects.exists())
    # ---- pages
    def test_public_pages_render(self):
        self.make()
        for name in ["home", "workshop_list", "login", "signup"]:
            self.assertEqual(self.client.get(reverse("workshops:" + name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("workshops:workshop_detail", args=[Workshop.objects.first().pk])).status_code, 200)

    def test_login_required_redirects(self):
        w = self.make()
        for url in [reverse("workshops:workshop_create"), reverse("workshops:workshop_update", args=[w.pk]),
                    reverse("workshops:workshop_delete", args=[w.pk]), reverse("workshops:proposal_create"), reverse("workshops:profile")]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("workshops:login"), r.url)

    # ---- CRUD
    def test_create_update_delete(self):
        self.client.login(username="staff", password="pw12345!x")
        r = self.client.post(reverse("workshops:workshop_create"), workshop_data())
        self.assertEqual(r.status_code, 302)
        w = Workshop.objects.get()
        self.assertEqual(w.created_by, self.staff)
        r = self.client.post(reverse("workshops:workshop_update", args=[w.pk]), workshop_data(title="Updated title"))
        self.assertEqual(r.status_code, 302)
        w.refresh_from_db()
        self.assertEqual(w.title, "Updated title")
        self.assertEqual(self.client.get(reverse("workshops:workshop_delete", args=[w.pk])).status_code, 200)
        self.client.post(reverse("workshops:workshop_delete", args=[w.pk]))
        self.assertFalse(Workshop.objects.exists())

    def test_ownership_and_staff(self):
        w = self.make(owner=self.alice)
        self.client.login(username="bob", password="pw12345!x")
        self.client.post(reverse("workshops:workshop_update", args=[w.pk]), workshop_data(title="Hacked"))
        self.client.post(reverse("workshops:workshop_delete", args=[w.pk]))
        w.refresh_from_db()
        self.assertNotEqual(w.title, "Hacked")
        self.client.logout()
        self.client.login(username="staff", password="pw12345!x")
        self.client.post(reverse("workshops:workshop_update", args=[w.pk]), workshop_data(title="Staff edit"))
        w.refresh_from_db()
        self.assertEqual(w.title, "Staff edit")
        self.client.post(reverse("workshops:workshop_delete", args=[w.pk]))
        self.assertFalse(Workshop.objects.exists())

    def test_workshop_validation(self):
        self.client.login(username="staff", password="pw12345!x")
        bad = [dict(seat_limit=0), dict(seat_limit=-5), dict(duration_minutes=0), dict(duration_minutes=999),
               dict(title=""), dict(session_date="not-a-date"), dict(session_date=future(-2))]
        for override in bad:
            r = self.client.post(reverse("workshops:workshop_create"), workshop_data(**override))
            self.assertEqual(r.status_code, 200, override)
        self.assertFalse(Workshop.objects.exists())

    def test_proposal_validation_and_save(self):
        self.client.login(username="alice", password="pw12345!x")
        data = dict(title="Proposal title", speaker_name="Dr X", contact_email="x@uni.edu", proposed_date=future(),
                    venue="Hall", seat_limit=20, duration_minutes=60, level="beginner",
                    description="A long enough description for the proposal.")
        for override in [dict(contact_email="nope"), dict(proposed_date=future(-1)), dict(seat_limit=0), dict(duration_minutes=-1)]:
            d = dict(data, **override)
            self.assertEqual(self.client.post(reverse("workshops:proposal_create"), d).status_code, 200, override)
        self.assertEqual(self.client.post(reverse("workshops:proposal_create"), data).status_code, 302)
        self.assertEqual(WorkshopProposal.objects.get().submitted_by, self.alice)

    # ---- pagination
    def test_pagination(self):
        for i in range(12):
            self.make(title=f"W{i}")
        r = self.client.get(reverse("workshops:workshop_list"))
        self.assertEqual(len(r.context["page_obj"].object_list), 5)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 3)
        self.assertEqual(self.client.get(reverse("workshops:workshop_list") + "?page=3").context["page_obj"].number, 3)
        self.assertEqual(self.client.get(reverse("workshops:workshop_list") + "?page=99").context["page_obj"].number, 3)
        self.assertEqual(self.client.get(reverse("workshops:workshop_list") + "?page=abc").context["page_obj"].number, 1)
        self.assertEqual(self.client.get(reverse("workshops:workshop_list") + "?page=-4").status_code, 200)
        self.assertContains(self.client.get(reverse("workshops:workshop_list") + "?page=2"), "Previous")

    def test_empty_state(self):
        self.assertContains(self.client.get(reverse("workshops:workshop_list")), "No workshops have been added yet")

    # ---- auth + images
    def test_signup_with_photo(self):
        photo = SimpleUploadedFile("me.png", image_bytes("PNG"), content_type="image/png")
        r = self.client.post(reverse("workshops:signup"), dict(username="newbie", email="n@x.edu", password1="Str0ng!pass99",
                                                       password2="Str0ng!pass99", photo=photo))
        self.assertEqual(r.status_code, 302)
        user = User.objects.get(username="newbie")
        self.assertTrue(user.workshop_profile.photo.name.startswith("workshops/profile_photos/"))
        self.assertContains(self.client.get(reverse("workshops:home")), user.workshop_profile.photo.url)

    def test_signup_rejects_bad_images(self):
        base = dict(username="u2", email="u2@x.edu", password1="Str0ng!pass99", password2="Str0ng!pass99")
        fake = SimpleUploadedFile("evil.png", b"this is not an image", content_type="image/png")
        wrong_ext = SimpleUploadedFile("pic.gif", image_bytes("GIF"), content_type="image/gif")
        big = SimpleUploadedFile("big.png", image_bytes("PNG") + b"0" * (2 * 1024 * 1024 + 1), content_type="image/png")
        for f in (fake, wrong_ext, big):
            r = self.client.post(reverse("workshops:signup"), dict(base, photo=f))
            self.assertEqual(r.status_code, 200, f.name)
        self.assertFalse(User.objects.filter(username="u2").exists())

    def test_profile_update_replaces_photo(self):
        self.client.login(username="alice", password="pw12345!x")
        def upload(name, fmt):
            return self.client.post(reverse("workshops:profile_edit"), dict(first_name="A", last_name="L", email="alice@x.edu",
                                    department="CS", bio="hi", photo=SimpleUploadedFile(name, image_bytes(fmt))))
        self.assertEqual(upload("one.webp", "WEBP").status_code, 302)
        first = Profile.objects.get(user=self.alice).photo
        first_path = first.path
        self.assertEqual(upload("two.jpg", "JPEG").status_code, 302)
        second = Profile.objects.get(user=self.alice).photo
        self.assertNotEqual(first.name, second.name)
        import os
        self.assertFalse(os.path.exists(first_path))  # old file removed
        self.assertTrue(os.path.exists(second.path))

    def test_logout_and_login(self):
        self.assertTrue(self.client.login(username="alice", password="pw12345!x"))
        self.assertEqual(self.client.post(reverse("workshops:logout")).status_code, 302)
        r = self.client.post(reverse("workshops:login"), dict(username="alice", password="wrong"))
        self.assertContains(r, "Please enter a correct")
