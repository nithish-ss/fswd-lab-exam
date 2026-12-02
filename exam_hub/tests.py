
"""
Integration tests for the combined Workshop Portal and Book Exchange application.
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
from workshops.models import (
    Profile as WorkshopProfile,
    Workshop,
)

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
        self.alice = User.objects.create_user(
            "alice", "alice@x.edu", PW
        )
        self.bob = User.objects.create_user(
            "bob", "bob@x.edu", PW
        )
        self.admin_user = User.objects.create_superuser(
            "root", "root@x.edu", PW
        )

    # ---------------------------------------------------------
    # ROUTING AND NAMESPACES
    # ---------------------------------------------------------

    def test_all_entry_points_respond(self):
        urls = [
            "/",
            "/workshops/",
            "/workshops/browse/",
            "/workshops/login/",
            "/workshops/signup/",
            "/books/",
            "/books/browse/",
            "/books/login/",
            "/books/signup/",
            "/admin/login/",
        ]

        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_namespaced_urls_resolve_to_the_right_prefix(self):
        self.assertEqual(reverse("landing"), "/")
        self.assertEqual(reverse("workshops:home"), "/workshops/")
        self.assertEqual(reverse("books:home"), "/books/")
        self.assertEqual(reverse("workshops:login"), "/workshops/login/")
        self.assertEqual(reverse("books:login"), "/books/login/")
        self.assertEqual(
            reverse("workshops:profile_edit"),
            "/workshops/profile/edit/"
        )
        self.assertEqual(
            reverse("books:profile_edit"),
            "/books/profile/edit/"
        )

    def test_bare_names_no_longer_exist(self):
        for name in ["home", "login", "logout", "signup", "profile"]:
            with self.assertRaises(NoReverseMatch, msg=name):
                reverse(name)

    def test_landing_links_to_both_apps(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="/workshops/"')
        self.assertContains(response, 'href="/books/"')

    def test_custom_404_page(self):
        response = self.client.get("/definitely/not/here/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "We could not find that page",
            status_code=404
        )

    # ---------------------------------------------------------
    # SYSTEM CHECKS AND MODELS
    # ---------------------------------------------------------

    def test_django_system_checks_are_clean(self):
        self.assertEqual(
            checks.run_checks(include_deployment_checks=False),
            []
        )

    def test_profile_reverse_accessors_do_not_collide(self):
        self.assertTrue(hasattr(User, "workshop_profile"))
        self.assertTrue(hasattr(User, "book_profile"))
        self.assertFalse(hasattr(User, "profile"))

    def test_new_user_gets_both_profiles(self):
        self.assertIsInstance(
            self.alice.workshop_profile,
            WorkshopProfile
        )
        self.assertIsInstance(
            self.alice.book_profile,
            BookProfile
        )
        self.assertEqual(WorkshopProfile.objects.count(), 3)
        self.assertEqual(BookProfile.objects.count(), 3)

    # ---------------------------------------------------------
    # TEMPLATES AND STATIC FILES
    # ---------------------------------------------------------

    def test_template_names_are_namespaced_and_unique(self):
        for generic in [
            "base.html",
            "home.html",
            "partials/avatar.html",
            "registration/login.html",
        ]:
            with self.assertRaises(TemplateDoesNotExist, msg=generic):
                get_template(generic)

        workshop_template = (
            get_template("workshops/base.html")
            .origin.name.replace("\\", "/")
        )

        book_template = (
            get_template("books/base.html")
            .origin.name.replace("\\", "/")
        )

        self.assertIn(
            "workshops/templates/workshops/base.html",
            workshop_template
        )
        self.assertIn(
            "books/templates/books/base.html",
            book_template
        )

    def test_static_files_are_namespaced_and_found(self):
        files = [
            "workshops/css/style.css",
            "workshops/js/app.js",
            "books/css/style.css",
            "books/js/app.js",
            "site/landing.css",
        ]

        for file_path in files:
            self.assertTrue(finders.find(file_path), file_path)

        self.assertIsNone(finders.find("css/style.css"))

    def test_each_app_loads_its_own_stylesheet(self):
        workshop_response = self.client.get("/workshops/")
        book_response = self.client.get("/books/")

        self.assertContains(
            workshop_response,
            "/static/workshops/css/style.css"
        )
        self.assertNotContains(workshop_response, "/static/books/")

        self.assertContains(
            book_response,
            "/static/books/css/style.css"
        )
        self.assertNotContains(book_response, "/static/workshops/")

    # ---------------------------------------------------------
    # SHARED AUTHENTICATION AND REDIRECTS
    # ---------------------------------------------------------

    def test_anonymous_users_are_sent_to_their_own_apps_login(self):
        response = self.client.get("/books/add/")
        self.assertRedirects(
            response,
            "/books/login/?next=/books/add/",
            fetch_redirect_response=False
        )

        response = self.client.get("/workshops/new/")
        self.assertRedirects(
            response,
            "/workshops/login/?next=/workshops/new/",
            fetch_redirect_response=False
        )

    def test_login_without_next_goes_to_that_apps_home(self):
        response = self.client.post(
            "/books/login/",
            {"username": "alice", "password": PW}
        )
        self.assertRedirects(
            response,
            "/books/",
            fetch_redirect_response=False
        )

        self.client.logout()

        response = self.client.post(
            "/workshops/login/",
            {"username": "alice", "password": PW}
        )
        self.assertRedirects(
            response,
            "/workshops/",
            fetch_redirect_response=False
        )

    def test_login_honours_next_parameter(self):
        response = self.client.post(
            "/books/login/",
            {
                "username": "alice",
                "password": PW,
                "next": "/books/add/",
            }
        )

        self.assertRedirects(
            response,
            "/books/add/",
            fetch_redirect_response=False
        )

    def test_one_login_works_in_both_apps(self):
        self.client.post(
            "/workshops/login/",
            {"username": "alice", "password": PW}
        )

        self.assertEqual(
            self.client.get("/books/my-shelf/").status_code,
            200
        )

        self.assertEqual(
            self.client.get("/workshops/proposals/").status_code,
            200
        )

        response = self.client.get("/workshops/new/")
        self.assertRedirects(
            response,
            "/workshops/proposals/new/",
            fetch_redirect_response=False
        )

    def test_logout_returns_to_the_same_app_and_logs_out_of_both(self):
        self.client.login(username="alice", password=PW)

        response = self.client.post("/books/logout/")
        self.assertRedirects(
            response,
            "/books/",
            fetch_redirect_response=False
        )

        self.assertEqual(
            self.client.get("/workshops/new/").status_code,
            302
        )

        self.client.login(username="alice", password=PW)

        response = self.client.post("/workshops/logout/")
        self.assertRedirects(
            response,
            "/workshops/",
            fetch_redirect_response=False
        )

    def test_logged_in_user_visiting_login_is_bounced_to_app_home(self):
        self.client.login(username="alice", password=PW)

        self.assertRedirects(
            self.client.get("/books/login/"),
            "/books/",
            fetch_redirect_response=False
        )

        self.assertRedirects(
            self.client.get("/workshops/login/"),
            "/workshops/",
            fetch_redirect_response=False
        )

    def test_signup_in_either_app_logs_in_and_creates_both_profiles(self):
        data = {
            "email": "n@x.edu",
            "password1": "Str0ng!pass99",
            "password2": "Str0ng!pass99",
        }

        response = self.client.post(
            "/books/signup/",
            dict(data, username="newbook")
        )

        self.assertRedirects(
            response,
            "/books/",
            fetch_redirect_response=False
        )

        self.assertEqual(
            self.client.get("/workshops/proposals/").status_code,
            200
        )

        response = self.client.get("/workshops/new/")
        self.assertRedirects(
            response,
            "/workshops/proposals/new/",
            fetch_redirect_response=False
        )

        user = User.objects.get(username="newbook")

        self.assertTrue(
            WorkshopProfile.objects.filter(user=user).exists()
        )
        self.assertTrue(
            BookProfile.objects.filter(user=user).exists()
        )

        self.client.logout()

        response = self.client.post(
            "/workshops/signup/",
            dict(
                data,
                username="newws",
                email="w@x.edu"
            )
        )

        self.assertRedirects(
            response,
            "/workshops/",
            fetch_redirect_response=False
        )

        self.assertTrue(
            BookProfile.objects.filter(user__username="newws").exists()
        )

    # ---------------------------------------------------------
    # COORDINATOR-ONLY WORKSHOP CREATION
    # ---------------------------------------------------------

    def test_normal_student_cannot_create_official_workshop(self):
        self.client.login(username="alice", password=PW)

        response = self.client.get("/workshops/new/")
        self.assertRedirects(
            response,
            "/workshops/proposals/new/",
            fetch_redirect_response=False
        )

        response = self.client.post(
            "/workshops/new/",
            {
                "title": "Student Workshop",
                "speaker_name": "Student Speaker",
            }
        )

        self.assertRedirects(
            response,
            "/workshops/proposals/new/",
            fetch_redirect_response=False
        )

        self.assertFalse(Workshop.objects.exists())

    def test_staff_can_open_workshop_creation_form(self):
        self.client.login(username="root", password=PW)

        response = self.client.get("/workshops/new/")
        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # IMAGE UPLOADS
    # ---------------------------------------------------------

    def test_uploads_go_to_separate_folders(self):
        data = {
            "email": "p@x.edu",
            "password1": "Str0ng!pass99",
            "password2": "Str0ng!pass99",
        }

        self.client.post(
            "/workshops/signup/",
            dict(
                data,
                username="pw",
                photo=SimpleUploadedFile(
                    "a.png",
                    image_bytes("PNG")
                )
            )
        )

        self.client.logout()

        self.client.post(
            "/books/signup/",
            dict(
                data,
                username="pb",
                email="pb@x.edu",
                avatar=SimpleUploadedFile(
                    "a.webp",
                    image_bytes("WEBP")
                )
            )
        )

        workshop_user = User.objects.get(username="pw")
        book_user = User.objects.get(username="pb")

        self.assertTrue(
            workshop_user.workshop_profile.photo.name.startswith(
                "workshops/profile_photos/"
            )
        )

        self.assertTrue(
            book_user.book_profile.avatar.name.startswith(
                "books/avatars/"
            )
        )

    def test_book_cover_upload_folder(self):
        self.client.login(username="alice", password=PW)

        self.client.post(
            "/books/add/",
            {
                "title": "Clean Code",
                "author": "R. Martin",
                "isbn": "978-0-13-235088-4",
                "edition": 1,
                "copy_count": 1,
                "availability_status": "available",
                "description": "",
                "cover": SimpleUploadedFile(
                    "c.jpg",
                    image_bytes("JPEG")
                ),
            }
        )

        self.assertTrue(
            Book.objects.get().cover.name.startswith("books/covers/")
        )

    def test_profile_images_are_validated_in_both_apps(self):
        self.client.login(username="alice", password=PW)

        bad_workshop_image = SimpleUploadedFile(
            "evil.png",
            b"not an image"
        )

        response = self.client.post(
            "/workshops/profile/edit/",
            {
                "first_name": "A",
                "last_name": "B",
                "email": "alice@x.edu",
                "department": "",
                "bio": "",
                "photo": bad_workshop_image,
            }
        )

        self.assertEqual(response.status_code, 200)

        bad_book_image = SimpleUploadedFile(
            "evil.png",
            b"not an image"
        )

        response = self.client.post(
            "/books/profile/edit/",
            {
                "first_name": "A",
                "last_name": "B",
                "email": "alice@x.edu",
                "residence": "",
                "bio": "",
                "avatar": bad_book_image,
            }
        )

        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # EVERY PAGE RENDERS
    # ---------------------------------------------------------

    def test_every_page_of_both_apps_renders_for_the_owner(self):
        workshop = Workshop.objects.create(
            title="Intro",
            speaker_name="S",
            session_date=timezone.now() + timedelta(days=2),
            venue="V",
            seat_limit=10,
            duration_minutes=60,
            description="d" * 30,
            created_by=self.alice,
        )

        book = Book.objects.create(
            title="T",
            author="A",
            isbn="9780132350884",
            edition=1,
            copy_count=1,
            owner=self.alice,
        )

        self.client.login(username="alice", password=PW)

        urls = [
            reverse("workshops:home"),
            reverse("workshops:workshop_list"),
            reverse("workshops:workshop_detail", args=[workshop.pk]),
            reverse("workshops:workshop_update", args=[workshop.pk]),
            reverse("workshops:workshop_delete", args=[workshop.pk]),
            reverse("workshops:proposal_create"),
            reverse("workshops:proposal_list"),
            reverse("workshops:profile"),
            reverse("workshops:profile_edit"),
            reverse("books:home"),
            reverse("books:book_list"),
            reverse("books:book_detail", args=[book.pk]),
            reverse("books:book_create"),
            reverse("books:book_update", args=[book.pk]),
            reverse("books:book_delete", args=[book.pk]),
            reverse("books:my_shelf"),
            reverse("books:profile"),
            reverse("books:profile_edit"),
            "/",
        ]

        for url in urls:
            self.assertEqual(
                self.client.get(url).status_code,
                200,
                url
            )

        response = self.client.get("/workshops/new/")
        self.assertRedirects(
            response,
            "/workshops/proposals/new/",
            fetch_redirect_response=False
        )

        self.client.logout()
        self.client.login(username="bob", password=PW)

        self.assertEqual(
            self.client.get(
                reverse("books:book_inquire", args=[book.pk])
            ).status_code,
            200
        )

    # ---------------------------------------------------------
    # BOOK OWNERSHIP PERMISSIONS
    # ---------------------------------------------------------

    def test_owner_only_rules_hold_in_the_combined_site(self):
        book = Book.objects.create(
            title="Mine",
            author="A",
            isbn="9780132350884",
            edition=1,
            copy_count=1,
            owner=self.alice,
        )

        self.client.login(username="bob", password=PW)

        self.assertNotContains(
            self.client.get(book.get_absolute_url()),
            "Edit listing"
        )

        response = self.client.post(
            reverse("books:book_delete", args=[book.pk])
        )

        self.assertRedirects(
            response,
            book.get_absolute_url(),
            fetch_redirect_response=False
        )

        self.assertTrue(
            Book.objects.filter(pk=book.pk).exists()
        )

    # ---------------------------------------------------------
    # ADMIN REGISTRATION
    # ---------------------------------------------------------

    def test_all_models_registered_in_one_admin_site(self):
        from books.models import Inquiry
        from workshops.models import WorkshopProposal

        models = [
            Workshop,
            WorkshopProposal,
            WorkshopProfile,
            Book,
            Inquiry,
            BookProfile,
        ]

        for model in models:
            self.assertIn(model, admin.site._registry, model.__name__)

    def test_admin_changelists_open(self):
        self.client.login(username="root", password=PW)

        model_names = [
            "workshops_workshop",
            "workshops_workshopproposal",
            "workshops_profile",
            "books_book",
            "books_inquiry",
            "books_profile",
        ]

        for name in model_names:
            response = self.client.get(
                reverse(f"admin:{name}_changelist")
            )
            self.assertEqual(response.status_code, 200, name)

        index = self.client.get(reverse("admin:index"))

        self.assertContains(index, "Workshops")
        self.assertContains(index, "Books")

    # ---------------------------------------------------------
    # SEED COMMANDS AND PAGINATION
    # ---------------------------------------------------------

    def test_seed_commands_have_distinct_names_and_paginate(self):
        call_command("seed_workshops", verbosity=0)
        call_command("seed_books", verbosity=0)

        self.assertEqual(Workshop.objects.count(), 12)
        self.assertEqual(Book.objects.count(), 12)

        for url in [
            "/workshops/browse/",
            "/books/browse/",
        ]:
            response = self.client.get(url)

            self.assertEqual(
                len(response.context["page_obj"].object_list),
                5,
                url
            )

            self.assertEqual(
                response.context["page_obj"].paginator.num_pages,
                3,
                url
            )

            last_page = self.client.get(url + "?page=999")
            self.assertEqual(
                last_page.context["page_obj"].number,
                3
            )

            first_page = self.client.get(url + "?page=abc")
            self.assertEqual(
                first_page.context["page_obj"].number,
                1
            )
