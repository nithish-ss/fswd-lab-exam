from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from books.models import Book

User = get_user_model()


def isbn13(first12):
    """Append the correct ISBN-13 check digit to 12 digits."""
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(first12))
    return first12 + str((10 - total % 10) % 10)


SAMPLE = [
    ("Introduction to Algorithms", "Thomas H. Cormen", "978026204630", 4, 2, "available", "The classic algorithms reference - CLRS."),
    ("Clean Code", "Robert C. Martin", "978013235088", 1, 1, "available", "A handbook of agile software craftsmanship."),
    ("Operating System Concepts", "Abraham Silberschatz", "978111800093", 10, 3, "reserved", "The dinosaur book, 10th edition."),
    ("Database System Concepts", "Abraham Silberschatz", "978007802215", 7, 2, "available", "Relational databases from first principles."),
    ("Computer Networks", "Andrew S. Tanenbaum", "978013212695", 5, 1, "borrowed", "Layered network design explained clearly."),
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell", "978013604259", 4, 2, "available", "The standard AI textbook."),
    ("Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "978125967151", 8, 1, "available", "Logic, sets, graphs and counting."),
    ("The Pragmatic Programmer", "Andrew Hunt", "978013595705", 2, 1, "reserved", "Your journey to mastery, 20th anniversary edition."),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "978144937332", 1, 2, "available", "The big ideas behind reliable, scalable systems."),
    ("Python Crash Course", "Eric Matthes", "978159327928", 3, 3, "borrowed", "A hands-on, project-based introduction to Python."),
    ("Computer Organization and Design", "David A. Patterson", "978012820331", 5, 1, "available", "The hardware/software interface (RISC-V edition)."),
    ("Research Methods for Postgraduates", "Tony Greenfield", "978111894512", 3, 1, "available", "A practical guide for dissertation writers."),
]


class Command(BaseCommand):
    help = "Create demo users and 12 sample books (safe to run more than once). Usage: python manage.py seed_books"

    def handle(self, *args, **options):
        owners = []
        for name, pw in [("demo_owner", "Owner@12345"), ("demo_reader", "Reader@12345")]:
            user, created = User.objects.get_or_create(username=name, defaults={"email": f"{name}@example.com"})
            if created:
                user.set_password(pw)
                user.save()
            owners.append(user)
        if Book.objects.exists():
            self.stdout.write(self.style.WARNING("Books already exist - nothing added."))
            return
        for i, (title, author, stem, edition, copies, status, desc) in enumerate(SAMPLE):
            Book.objects.create(title=title, author=author, isbn=isbn13(stem), edition=edition, copy_count=copies,
                                availability_status=status, description=desc, owner=owners[i % 2])
        self.stdout.write(self.style.SUCCESS(
            "Created 12 books. Demo logins -> demo_owner / Owner@12345, demo_reader / Reader@12345"
        ))
