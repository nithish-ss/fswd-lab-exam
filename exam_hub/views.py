from django.shortcuts import render

from books.models import Book
from workshops.models import Workshop


def landing(request):
    """Front door of the combined site: two cards, one per exam question."""
    context = {
        "workshop_count": Workshop.objects.count(),
        "book_count": Book.objects.count(),
    }
    return render(request, "landing.html", context)
