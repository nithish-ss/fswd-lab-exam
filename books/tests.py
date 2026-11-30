import io
import os
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Book, Inquiry
from .validators import validate_isbn

User = get_user_model()
TMP_MEDIA = tempfile.mkdtemp()
GOOD_ISBN13 = "978-0-13-235088-4"
GOOD_ISBN10 = "0-306-40615-2"


def image_bytes(fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "green").save(buf, fmt)
    return buf.getvalue()


def book_data(**over):
    data = dict(title="Clean Code", author="Robert Martin", isbn=GOOD_ISBN13, edition=1, copy_count=2,
                availability_status="available", description="A handbook.")
    data.update(over)
    return data


class IsbnTests(TestCase):
    def test_valid(self):
        for v in [GOOD_ISBN13, "9780132350884", GOOD_ISBN10, "0306406152", "0 8044 2957 X", "080442957X"]:
            validate_isbn(v)

    def test_invalid(self):
        for v in ["", "123", "abcdefghij", "9780132350885", "0306406153", "12345678901234", "978-0-13-23508"]:
            with self.assertRaises(ValidationError, msg=v):
                validate_isbn(v)

    @override_settings(ISBN_VERIFY_CHECKSUM=False)
    def test_checksum_can_be_disabled(self):
        validate_isbn("1234567890")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class BookExchangeTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@x.com", "pw12345!x")
        self.bob = User.objects.create_user("bob", "bob@x.com", "pw12345!x")
        self.staff = User.objects.create_user("staff", "s@x.com", "pw12345!x", is_staff=True)

    def make(self, owner=None, **kw):
        base = dict(title="T", author="A", isbn="9780132350884", edition=1, copy_count=1, owner=owner or self.alice)
        base.update(kw)
        return Book.objects.create(**base)

    def test_public_pages(self):
        b = self.make()
        for url in [reverse("books:home"), reverse("books:book_list"), reverse("books:login"), reverse("books:signup"), b.get_absolute_url()]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_required(self):
        b = self.make()
        for url in [reverse("books:book_create"), reverse("books:book_update", args=[b.pk]), reverse("books:book_delete", args=[b.pk]),
                    reverse("books:book_inquire", args=[b.pk]), reverse("books:my_shelf"), reverse("books:profile")]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn(reverse("books:login"), r.url)

    def test_crud_flow(self):
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.post(reverse("books:book_create"), book_data()).status_code, 302)
        b = Book.objects.get()
        self.assertEqual(b.owner, self.alice)
        self.assertEqual(b.isbn, "9780132350884")  # hyphens stripped
        self.client.post(reverse("books:book_update", args=[b.pk]), book_data(title="Clean Code 2", availability_status="borrowed"))
        b.refresh_from_db()
        self.assertEqual((b.title, b.availability_status), ("Clean Code 2", "borrowed"))
        self.assertEqual(self.client.get(reverse("books:book_delete", args=[b.pk])).status_code, 200)
        self.client.post(reverse("books:book_delete", args=[b.pk]))
        self.assertFalse(Book.objects.exists())

    def test_ownership_enforced(self):
        b = self.make(owner=self.alice, title="Mine")
        self.client.login(username="bob", password="pw12345!x")
        self.client.post(reverse("books:book_update", args=[b.pk]), book_data(title="Stolen"))
        self.client.post(reverse("books:book_delete", args=[b.pk]))
        b.refresh_from_db()
        self.assertEqual(b.title, "Mine")
        self.assertNotContains(self.client.get(b.get_absolute_url()), "Edit listing")
        # Owner-only: even a staff user cannot edit or delete someone else's listing from the site.
        self.client.logout()
        self.client.login(username="staff", password="pw12345!x")
        self.assertNotContains(self.client.get(b.get_absolute_url()), "Edit listing")
        self.client.post(reverse("books:book_update", args=[b.pk]), book_data(title="Staff edit"))
        self.client.post(reverse("books:book_delete", args=[b.pk]))
        b.refresh_from_db()
        self.assertEqual(b.title, "Mine")
        # ...while the owner can.
        self.client.logout()
        self.client.login(username="alice", password="pw12345!x")
        self.assertContains(self.client.get(b.get_absolute_url()), "Edit listing")
        self.client.post(reverse("books:book_update", args=[b.pk]), book_data(title="Owner edit"))
        b.refresh_from_db()
        self.assertEqual(b.title, "Owner edit")
        self.client.post(reverse("books:book_delete", args=[b.pk]))
        self.assertFalse(Book.objects.exists())

    def test_book_validation(self):
        self.client.login(username="alice", password="pw12345!x")
        bad = [dict(title=""), dict(title="   "), dict(author=""), dict(isbn=""), dict(isbn="12345"), dict(isbn="9780132350885"),
               dict(isbn="ABCDEFGHIJ"), dict(edition=0), dict(edition=-1), dict(copy_count=0), dict(copy_count=101),
               dict(availability_status="lost"), dict(availability_status="")]
        for override in bad:
            r = self.client.post(reverse("books:book_create"), book_data(**override))
            self.assertEqual(r.status_code, 200, override)
        self.assertFalse(Book.objects.exists())
        for ok in [dict(copy_count=1), dict(copy_count=100), dict(isbn=GOOD_ISBN10), dict(isbn="080442957X")]:
            self.assertEqual(self.client.post(reverse("books:book_create"), book_data(**ok)).status_code, 302, ok)

    def test_cover_validation(self):
        self.client.login(username="alice", password="pw12345!x")
        fake = SimpleUploadedFile("c.png", b"not an image")
        self.assertEqual(self.client.post(reverse("books:book_create"), book_data(cover=fake)).status_code, 200)
        good = SimpleUploadedFile("c.jpg", image_bytes("JPEG"))
        self.assertEqual(self.client.post(reverse("books:book_create"), book_data(cover=good)).status_code, 302)
        book = Book.objects.get()
        self.assertContains(self.client.get(book.get_absolute_url()), book.cover.url)

    def test_inquiry(self):
        b = self.make(owner=self.alice)
        self.client.login(username="bob", password="pw12345!x")
        url = reverse("books:book_inquire", args=[b.pk])
        for bad in [dict(requester_name="", email="a@b.com", message="Hello there friend"),
                    dict(requester_name="Bob", email="not-an-email", message="Hello there friend"),
                    dict(requester_name="Bob", email="a@b.com", message=""),
                    dict(requester_name="Bob", email="a@b.com", message="short")]:
            self.assertEqual(self.client.post(url, bad).status_code, 200, bad)
        self.assertFalse(Inquiry.objects.exists())
        r = self.client.post(url, dict(requester_name="Bob", email="bob@x.com", message="Can I borrow this please?"))
        self.assertEqual(r.status_code, 302)
        inq = Inquiry.objects.get()
        self.assertEqual((inq.book, inq.requester), (b, self.bob))
        # owner sees it; own book cannot be requested by owner
        self.client.logout()
        self.client.login(username="alice", password="pw12345!x")
        self.assertContains(self.client.get(b.get_absolute_url()), "Can I borrow this please?")
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_pagination(self):
        for i in range(12):
            self.make(title=f"Book {i}")
        base = reverse("books:book_list")
        r = self.client.get(base)
        self.assertEqual(len(r.context["page_obj"].object_list), 5)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 3)
        self.assertEqual(self.client.get(base + "?page=2").context["page_obj"].number, 2)
        self.assertEqual(self.client.get(base + "?page=999").context["page_obj"].number, 3)
        self.assertEqual(self.client.get(base + "?page=zzz").context["page_obj"].number, 1)
        self.assertEqual(self.client.get(base + "?page=0").status_code, 200)
        self.assertContains(self.client.get(base + "?page=2"), "Next")

    def test_filter_and_empty_state(self):
        self.assertContains(self.client.get(reverse("books:book_list")), "No books have been listed yet")
        self.make(title="Alpha", availability_status="borrowed")
        self.make(title="Beta")
        r = self.client.get(reverse("books:book_list") + "?status=borrowed")
        self.assertEqual(r.context["total"], 1)
        self.assertContains(self.client.get(reverse("books:book_list") + "?q=zzzz"), "Nothing matches")

    def test_signup_avatar_and_replacement(self):
        avatar = SimpleUploadedFile("me.webp", image_bytes("WEBP"))
        r = self.client.post(reverse("books:signup"), dict(username="newbie", email="n@x.com", password1="Str0ng!pass99",
                                                       password2="Str0ng!pass99", avatar=avatar))
        self.assertEqual(r.status_code, 302)
        user = User.objects.get(username="newbie")
        first = user.book_profile.avatar.path
        self.assertTrue(os.path.exists(first))
        self.assertContains(self.client.get(reverse("books:home")), user.book_profile.avatar.url)
        self.client.post(reverse("books:profile_edit"), dict(first_name="N", last_name="B", email="n@x.com", residence="Block C",
                         bio="", avatar=SimpleUploadedFile("new.png", image_bytes("PNG"))))
        user.book_profile.refresh_from_db()
        self.assertTrue(user.book_profile.avatar.name.endswith(".png"))
        self.assertFalse(os.path.exists(first))

    def test_bad_avatars_rejected(self):
        base = dict(username="u2", email="u2@x.com", password1="Str0ng!pass99", password2="Str0ng!pass99")
        files = [SimpleUploadedFile("x.png", b"fake"), SimpleUploadedFile("x.gif", image_bytes("GIF")),
                 SimpleUploadedFile("big.png", image_bytes("PNG") + b"0" * (2 * 1024 * 1024 + 1))]
        for f in files:
            self.assertEqual(self.client.post(reverse("books:signup"), dict(base, avatar=f)).status_code, 200, f.name)
        self.assertFalse(User.objects.filter(username="u2").exists())
