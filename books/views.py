from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BookForm, InquiryForm, ProfileForm, SignupForm, UserUpdateForm
from .models import Book, Inquiry, Profile

PAGE_SIZE = 5

# Anonymous visitors are sent to THIS app's own login page (not a project-wide one).
app_login_required = login_required(login_url="books:login")


def can_manage(user, book):
    """Owner-only rule: only the user who listed a book may edit or delete it.
    (Administrators moderate listings through the Django admin site instead.)"""
    return user.is_authenticated and book.owner_id == user.id


# ---------------------------------------------------------------- public pages
def home(request):
    context = {
        "recent_books": Book.objects.select_related("owner")[:6],
        "total_books": Book.objects.count(),
        "available_books": Book.objects.filter(availability_status=Book.AVAILABLE).count(),
    }
    return render(request, "books/home.html", context)


def book_list(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    books = Book.objects.select_related("owner")
    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query.replace("-", "")))
    if status in dict(Book.STATUS_CHOICES):
        books = books.filter(availability_status=status)
    else:
        status = ""

    paginator = Paginator(books, PAGE_SIZE)
    raw_page = request.GET.get("page", "")
    # get_page() never raises: a non-number gives page 1, an out-of-range number gives the last page.
    page_obj = paginator.get_page(raw_page)
    if raw_page and raw_page != str(page_obj.number):
        messages.info(request, f"Page '{raw_page}' does not exist, so page {page_obj.number} is shown instead.")

    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "page_obj": page_obj,
        "page_range": paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1),
        "query": query,
        "status": status,
        "status_choices": Book.STATUS_CHOICES,
        "qs": params.urlencode(),
        "total": paginator.count,
    }
    return render(request, "books/book_list.html", context)


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("owner"), pk=pk)
    context = {"book": book, "can_manage": can_manage(request.user, book)}
    if can_manage(request.user, book):
        context["inquiries"] = book.inquiries.all()
    return render(request, "books/book_detail.html", context)


# ---------------------------------------------------------------- book CRUD
@app_login_required
def book_create(request):
    form = BookForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        book = form.save(commit=False)
        book.owner = request.user
        book.save()
        messages.success(request, f"'{book.title}' was listed on the exchange.")
        return redirect(book)
    if request.method == "POST":
        messages.error(request, "Please correct the errors below.")
    return render(request, "books/book_form.html", {"form": form, "mode": "create"})


@app_login_required
def book_update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if not can_manage(request.user, book):
        messages.error(request, "You can only edit your own listings.")
        return redirect(book)
    form = BookForm(request.POST or None, request.FILES or None, instance=book)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"'{book.title}' was updated.")
        return redirect(book)
    if request.method == "POST":
        messages.error(request, "Please correct the errors below.")
    return render(request, "books/book_form.html", {"form": form, "mode": "edit", "book": book})


@app_login_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if not can_manage(request.user, book):
        messages.error(request, "You can only delete your own listings.")
        return redirect(book)
    if request.method == "POST":
        title = book.title
        if book.cover:
            book.cover.delete(save=False)
        book.delete()
        messages.success(request, f"'{title}' was removed from the exchange.")
        return redirect("books:book_list")
    return render(request, "books/book_confirm_delete.html", {"book": book})


# ---------------------------------------------------------------- inquiries
@app_login_required
def book_inquire(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.owner_id == request.user.id:
        messages.warning(request, "This is your own book - nobody to ask!")
        return redirect(book)
    initial = {"requester_name": request.user.get_full_name() or request.user.username, "email": request.user.email}
    form = InquiryForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        inquiry = form.save(commit=False)
        inquiry.book = book
        inquiry.requester = request.user
        inquiry.save()
        messages.success(request, f"Your request for '{book.title}' was sent to {book.owner.username}.")
        return redirect(book)
    if request.method == "POST":
        messages.error(request, "Your request could not be sent. Please fix the errors below.")
    return render(request, "books/book_inquire.html", {"form": form, "book": book})


@app_login_required
def my_shelf(request):
    my_books = Book.objects.filter(owner=request.user)
    received = Inquiry.objects.filter(book__owner=request.user).select_related("book")
    sent = Inquiry.objects.filter(requester=request.user).select_related("book")
    return render(request, "books/my_shelf.html", {"my_books": my_books, "received": received, "sent": sent})


# ---------------------------------------------------------------- accounts
def signup(request):
    if request.user.is_authenticated:
        return redirect("books:home")
    form = SignupForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to the exchange, {user.username}!")
        return redirect("books:home")
    if request.method == "POST":
        messages.error(request, "Sign-up failed. Please check the highlighted fields.")
    return render(request, "books/registration/signup.html", {"form": form})


@app_login_required
def profile(request):
    return render(request, "books/registration/profile.html", {"my_books": Book.objects.filter(owner=request.user)})


@app_login_required
def profile_edit(request):
    profile_obj, _ = Profile.objects.get_or_create(user=request.user)
    user_form = UserUpdateForm(request.POST or None, instance=request.user)
    profile_form = ProfileForm(request.POST or None, request.FILES or None, instance=profile_obj)
    if request.method == "POST":
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile was updated.")
            return redirect("books:profile")
        messages.error(request, "Please correct the errors below.")
    return render(request, "books/registration/profile_edit.html", {"user_form": user_form, "profile_form": profile_form})
