"""
Integration tests: do the two apps genuinely work side by side in ONE Django project?

The per-app tests (workshops/tests.py, books/tests.py) check each question's own features.
These tests check the *combination*: URL namespaces, template and static name clashes, the two
Profile models, shared login, login/logout redirects, admin registration, upload folders and seed commands.
"""
import io
import shutil
import tempfile
from datetime import timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core import checks
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from PIL import Image

from books.models import Book, Profile as BookProfile
from workshops.models import Profile as WorkshopProfile, Workshop

User = get_user_model()
TMP_MEDIA = tempfile.mkdtemp()
PW = "pw12345!x"


def image_bytes(fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "purple").save(buf, fmt)
    return buf.getvalue()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class CombinedSiteTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@x.edu", PW)
        self.bob = User.objects.create_user("bob", "bob@x.edu", PW)
        self.admin_user = User.objects.create_superuser("root", "root@x.edu", PW)

    # ------------------------------------------------------------ routing & namespaces
    def test_all_entry_points_respond(self):
        for url in ["/", "/workshops/", "/workshops/browse/", "/workshops/login/", "/workshops/signup/",
                    "/books/", "/books/browse/", "/books/login/", "/books/signup/", "/admin/login/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_namespaced_urls_resolve_to_the_right_prefix(self):
        self.assertEqual(reverse("landing"), "/")
        self.assertEqual(reverse("workshops:home"), "/workshops/")
        self.assertEqual(reverse("books:home"), "/books/")
        self.assertEqual(reverse("workshops:login"), "/workshops/login/")
        self.assertEqual(reverse("books:login"), "/books/login/")
        self.assertEqual(reverse("workshops:profile_edit"), "/workshops/profile/edit/")
        self.assertEqual(reverse("books:profile_edit"), "/books/profile/edit/")

    def test_bare_names_no_longer_exist(self):
        """Without a namespace 'home'/'login' would be ambiguous - make sure nothing relies on them."""
        for name in ["home", "login", "logout", "signup", "profile"]:
            with self.assertRaises(NoReverseMatch, msg=name):
                reverse(name)

    def test_landing_links_to_both_apps(self):
        r = self.client.get("/")
        self.assertContains(r, 'href="/workshops/"')
        self.assertContains(r, 'href="/books/"')

    def test_custom_404_page(self):
        r = self.client.get("/definitely/not/here/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "We could not find that page", status_code=404)

    # ------------------------------------------------------------ system checks / models
    def test_django_system_checks_are_clean(self):
        self.assertEqual(checks.run_checks(include_deployment_checks=False), [])

    def test_profile_reverse_accessors_do_not_collide(self):
        self.assertTrue(hasattr(User, "workshop_profile"))
        self.assertTrue(hasattr(User, "book_profile"))
        self.assertFalse(hasattr(User, "profile"))

    def test_new_user_gets_both_profiles(self):
        self.assertIsInstance(self.alice.workshop_profile, WorkshopProfile)
        self.assertIsInstance(self.alice.book_profile, BookProfile)
        self.assertEqual(WorkshopProfile.objects.count(), 3)
        self.assertEqual(BookProfile.objects.count(), 3)

    # ------------------------------------------------------------ templates & static
    def test_template_names_are_namespaced_and_unique(self):
        for generic in ["base.html", "home.html", "partials/avatar.html", "registration/login.html"]:
            with self.assertRaises(TemplateDoesNotExist, msg=generic):
                get_template(generic)
        w = get_template("workshops/base.html").origin.name.replace("\\", "/")
        b = get_template("books/base.html").origin.name.replace("\\", "/")
        self.assertIn("workshops/templates/workshops/base.html", w)
        self.assertIn("books/templates/books/base.html", b)

    def test_static_files_are_namespaced_and_found(self):
        for rel in ["workshops/css/style.css", "workshops/js/app.js", "books/css/style.css", "books/js/app.js",
                    "site/landing.css"]:
            self.assertTrue(finders.find(rel), rel)
        self.assertIsNone(finders.find("css/style.css"))  # generic name must not exist (would clash)

    def test_each_app_loads_its_own_stylesheet(self):
        self.assertContains(self.client.get("/workshops/"), "/static/workshops/css/style.css")
        self.assertNotContains(self.client.get("/workshops/"), "/static/books/")
        self.assertContains(self.client.get("/books/"), "/static/books/css/style.css")
        self.assertNotContains(self.client.get("/books/"), "/static/workshops/")

    # ------------------------------------------------------------ shared auth + redirects
    def test_anonymous_users_are_sent_to_their_own_apps_login(self):
        r = self.client.get("/books/add/")
        self.assertRedirects(r, "/books/login/?next=/books/add/", fetch_redirect_response=False)
        r = self.client.get("/workshops/new/")
        self.assertRedirects(r, "/workshops/login/?next=/workshops/new/", fetch_redirect_response=False)

    def test_login_without_next_goes_to_that_apps_home(self):
        r = self.client.post("/books/login/", {"username": "alice", "password": PW})
        self.assertRedirects(r, "/books/", fetch_redirect_response=False)
        self.client.logout()
        r = self.client.post("/workshops/login/", {"username": "alice", "password": PW})
        self.assertRedirects(r, "/workshops/", fetch_redirect_response=False)

    def test_login_honours_next_parameter(self):
        r = self.client.post("/books/login/", {"username": "alice", "password": PW, "next": "/books/add/"})
        self.assertRedirects(r, "/books/add/", fetch_redirect_response=False)

    def test_one_login_works_in_both_apps(self):
        self.client.post("/workshops/login/", {"username": "alice", "password": PW})
        self.assertEqual(self.client.get("/books/my-shelf/").status_code, 200)
        self.assertEqual(self.client.get("/workshops/new/").status_code, 200)

    def test_logout_returns_to_the_same_app_and_logs_out_of_both(self):
        self.client.login(username="alice", password=PW)
        r = self.client.post("/books/logout/")
        self.assertRedirects(r, "/books/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/workshops/new/").status_code, 302)  # logged out everywhere
        self.client.login(username="alice", password=PW)
        r = self.client.post("/workshops/logout/")
        self.assertRedirects(r, "/workshops/", fetch_redirect_response=False)

    def test_logged_in_user_visiting_login_is_bounced_to_app_home(self):
        self.client.login(username="alice", password=PW)
        self.assertRedirects(self.client.get("/books/login/"), "/books/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/workshops/login/"), "/workshops/", fetch_redirect_response=False)

    def test_signup_in_either_app_logs_in_and_creates_both_profiles(self):
        data = dict(email="n@x.edu", password1="Str0ng!pass99", password2="Str0ng!pass99")
        r = self.client.post("/books/signup/", dict(data, username="newbook"))
        self.assertRedirects(r, "/books/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/workshops/new/").status_code, 200)  # already logged in
        user = User.objects.get(username="newbook")
        self.assertTrue(WorkshopProfile.objects.filter(user=user).exists())
        self.client.logout()
        r = self.client.post("/workshops/signup/", dict(data, username="newws", email="w@x.edu"))
        self.assertRedirects(r, "/workshops/", fetch_redirect_response=False)
        self.assertTrue(BookProfile.objects.filter(user__username="newws").exists())

    # ------------------------------------------------------------ uploads
    def test_uploads_go_to_separate_folders(self):
        data = dict(email="p@x.edu", password1="Str0ng!pass99", password2="Str0ng!pass99")
        self.client.post("/workshops/signup/", dict(data, username="pw", photo=SimpleUploadedFile("a.png", image_bytes("PNG"))))
        self.client.logout()
        self.client.post("/books/signup/", dict(data, username="pb", email="pb@x.edu", avatar=SimpleUploadedFile("a.webp", image_bytes("WEBP"))))
        self.assertTrue(User.objects.get(username="pw").workshop_profile.photo.name.startswith("workshops/profile_photos/"))
        self.assertTrue(User.objects.get(username="pb").book_profile.avatar.name.startswith("books/avatars/"))

    def test_book_cover_upload_folder(self):
        self.client.login(username="alice", password=PW)
        self.client.post("/books/add/", dict(title="Clean Code", author="R. Martin", isbn="978-0-13-235088-4", edition=1,
                                              copy_count=1, availability_status="available", description="",
                                              cover=SimpleUploadedFile("c.jpg", image_bytes("JPEG"))))
        self.assertTrue(Book.objects.get().cover.name.startswith("books/covers/"))

    def test_profile_images_are_validated_in_both_apps(self):
        self.client.login(username="alice", password=PW)
        bad = SimpleUploadedFile("evil.png", b"not an image")
        r = self.client.post("/workshops/profile/edit/", dict(first_name="A", last_name="B", email="alice@x.edu", department="", bio="", photo=bad))
        self.assertEqual(r.status_code, 200)
        bad = SimpleUploadedFile("evil.png", b"not an image")
        r = self.client.post("/books/profile/edit/", dict(first_name="A", last_name="B", email="alice@x.edu", residence="", bio="", avatar=bad))
        self.assertEqual(r.status_code, 200)

    # ------------------------------------------------------------ every page renders
    def test_every_page_of_both_apps_renders_for_the_owner(self):
        w = Workshop.objects.create(title="Intro", speaker_name="S", session_date=timezone.now() + timedelta(days=2),
                                    venue="V", seat_limit=10, duration_minutes=60, description="d" * 30, created_by=self.alice)
        b = Book.objects.create(title="T", author="A", isbn="9780132350884", edition=1, copy_count=1, owner=self.alice)
        self.client.login(username="alice", password=PW)
        urls = [
            reverse("workshops:home"), reverse("workshops:workshop_list"), reverse("workshops:workshop_detail", args=[w.pk]),
            reverse("workshops:workshop_create"), reverse("workshops:workshop_update", args=[w.pk]),
            reverse("workshops:workshop_delete", args=[w.pk]), reverse("workshops:proposal_create"),
            reverse("workshops:proposal_list"), reverse("workshops:profile"), reverse("workshops:profile_edit"),
            reverse("books:home"), reverse("books:book_list"), reverse("books:book_detail", args=[b.pk]),
            reverse("books:book_create"), reverse("books:book_update", args=[b.pk]), reverse("books:book_delete", args=[b.pk]),
            reverse("books:my_shelf"), reverse("books:profile"), reverse("books:profile_edit"), "/",
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        # inquiry form is for somebody else's book
        self.client.logout()
        self.client.login(username="bob", password=PW)
        self.assertEqual(self.client.get(reverse("books:book_inquire", args=[b.pk])).status_code, 200)

    def test_owner_only_rules_hold_in_the_combined_site(self):
        b = Book.objects.create(title="Mine", author="A", isbn="9780132350884", edition=1, copy_count=1, owner=self.alice)
        self.client.login(username="root", password=PW)  # superuser: still NOT the owner
        self.assertNotContains(self.client.get(b.get_absolute_url()), "Edit listing")
        self.client.post(reverse("books:book_delete", args=[b.pk]))
        self.assertTrue(Book.objects.filter(pk=b.pk).exists())

    # ------------------------------------------------------------ admin
    def test_all_models_registered_in_one_admin_site(self):
        from books.models import Inquiry
        from workshops.models import WorkshopProposal
        for model in [Workshop, WorkshopProposal, WorkshopProfile, Book, Inquiry, BookProfile]:
            self.assertIn(model, admin.site._registry, model.__name__)

    def test_admin_changelists_open(self):
        self.client.login(username="root", password=PW)
        for name in ["workshops_workshop", "workshops_workshopproposal", "workshops_profile",
                     "books_book", "books_inquiry", "books_profile"]:
            r = self.client.get(reverse(f"admin:{name}_changelist"))
            self.assertEqual(r.status_code, 200, name)
        index = self.client.get(reverse("admin:index"))
        self.assertContains(index, "Workshops")
        self.assertContains(index, "Books")

    # ------------------------------------------------------------ seed commands
    def test_seed_commands_have_distinct_names_and_paginate(self):
        call_command("seed_workshops", verbosity=0)
        call_command("seed_books", verbosity=0)
        self.assertEqual(Workshop.objects.count(), 12)
        self.assertEqual(Book.objects.count(), 12)
        for url in ["/workshops/browse/", "/books/browse/"]:
            r = self.client.get(url)
            self.assertEqual(len(r.context["page_obj"].object_list), 5, url)
            self.assertEqual(r.context["page_obj"].paginator.num_pages, 3, url)
            self.assertEqual(self.client.get(url + "?page=999").context["page_obj"].number, 3)
            self.assertEqual(self.client.get(url + "?page=abc").context["page_obj"].number, 1)
