from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from workshops.models import Workshop

User = get_user_model()

SAMPLE = [
    ("Intro to Django ORM", "Dr. Meera Nair", "Lab 101", 40, 120, "beginner",
     "Models, migrations and queries from scratch, with a live-coding session on the Django ORM."),
    ("Practical Machine Learning with scikit-learn", "Prof. Arvind Rao", "Seminar Hall A", 60, 150, "intermediate",
     "Build, evaluate and tune classical ML pipelines on real campus datasets."),
    ("Secure Web Development", "Ms. Kavya Iyer", "Lab 203", 35, 90, "intermediate",
     "CSRF, XSS, SQL injection and safe authentication, demonstrated on deliberately weak apps."),
    ("Git & GitHub for Research Teams", "Mr. Rohan Das", "Lab 102", 50, 90, "beginner",
     "Branching, pull requests and reproducible research repositories for postgraduate teams."),
    ("Deploying Python Apps on PythonAnywhere", "Dr. Sana Khan", "Lab 101", 30, 60, "beginner",
     "From local project to a live URL: WSGI, static files, media and environment variables."),
    ("Research Colloquium: Graph Neural Networks", "Prof. Leena Thomas", "Auditorium", 150, 75, "advanced",
     "A departmental colloquium on recent advances in graph representation learning."),
    ("Data Visualisation with Matplotlib", "Mr. Vikram Sethi", "Lab 204", 45, 120, "beginner",
     "Turn tables into clear, honest, publication-ready figures."),
    ("Writing Your First Research Paper", "Dr. Anita Joshi", "Seminar Hall B", 80, 90, "beginner",
     "Structure, citations and common pitfalls when writing a first conference paper."),
    ("Docker for Reproducible Experiments", "Mr. Imran Qureshi", "Lab 205", 30, 120, "advanced",
     "Containerise research code so results can be reproduced on any machine."),
    ("SQL Performance Tuning", "Ms. Priya Menon", "Lab 103", 40, 105, "intermediate",
     "Indexes, query plans and common mistakes, using SQLite and PostgreSQL."),
    ("Responsive Layouts with HTML & CSS", "Mr. Aditya Verma", "Lab 104", 45, 90, "beginner",
     "Flexbox, grid and media queries: build a mobile-first page in one session."),
    ("Seminar Series: Ethics in AI", "Prof. Farah Siddiqui", "Auditorium", 120, 60, "intermediate",
     "Open discussion on fairness, accountability and transparency in AI systems."),
]


class Command(BaseCommand):
    help = "Create demo users and 12 sample workshops (safe to run more than once). Usage: python manage.py seed_workshops"

    def handle(self, *args, **options):
        coordinator, created = User.objects.get_or_create(
            username="coordinator", defaults={"email": "coordinator@example.edu", "is_staff": True}
        )
        if created:
            coordinator.set_password("Coord@12345")
            coordinator.save()
        student, created = User.objects.get_or_create(username="student", defaults={"email": "student@example.edu"})
        if created:
            student.set_password("Student@12345")
            student.save()

        if Workshop.objects.exists():
            self.stdout.write(self.style.WARNING("Workshops already exist - nothing added."))
            return

        start = timezone.now().replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=3)
        for index, (title, speaker, venue, seats, minutes, level, description) in enumerate(SAMPLE):
            Workshop.objects.create(
                title=title, speaker_name=speaker, venue=venue, seat_limit=seats, duration_minutes=minutes,
                level=level, description=description, session_date=start + timedelta(days=index * 2),
                created_by=coordinator if index % 3 else student,
            )
        self.stdout.write(self.style.SUCCESS(
            "Created 12 workshops. Demo logins -> coordinator / Coord@12345 (staff), student / Student@12345"
        ))
