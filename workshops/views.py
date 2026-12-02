from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ProfileForm, SignupForm, UserUpdateForm, WorkshopForm, WorkshopProposalForm
from .models import Profile, Workshop, WorkshopProposal

PAGE_SIZE = 5

# Anonymous visitors are sent to THIS app's own login page (not a project-wide one).
app_login_required = login_required(login_url="workshops:login")


def can_manage(user, workshop):
    """Owners manage their own workshops; staff (coordinators) manage all of them."""
    return user.is_authenticated and (user.is_staff or workshop.created_by_id == user.id)


# ---------------------------------------------------------------- public pages
def home(request):
    upcoming = Workshop.objects.filter(session_date__gte=timezone.now()).select_related("created_by")[:6]
    context = {
        "upcoming": upcoming,
        "total_workshops": Workshop.objects.count(),
        "total_upcoming": Workshop.objects.filter(session_date__gte=timezone.now()).count(),
    }
    return render(request, "workshops/home.html", context)


def workshop_list(request):
    query = request.GET.get("q", "").strip()
    when = request.GET.get("when", "all")
    workshops = Workshop.objects.select_related("created_by")
    if query:
        workshops = workshops.filter(
            Q(title__icontains=query) | Q(speaker_name__icontains=query) | Q(venue__icontains=query)
        )
    if when == "upcoming":
        workshops = workshops.filter(session_date__gte=timezone.now())
    elif when == "past":
        workshops = workshops.filter(session_date__lt=timezone.now()).order_by("-session_date")

    paginator = Paginator(workshops, PAGE_SIZE)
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
        "when": when,
        "qs": params.urlencode(),
        "total": paginator.count,
    }
    return render(request, "workshops/list.html", context)


def workshop_detail(request, pk):
    workshop = get_object_or_404(Workshop.objects.select_related("created_by"), pk=pk)
    return render(request, "workshops/detail.html", {"workshop": workshop, "can_manage": can_manage(request.user, workshop)})


# ---------------------------------------------------------------- workshop CRUD

@app_login_required
def workshop_create(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "Only department coordinators can create official workshops. Please submit a proposal for review."
        )
        return redirect("workshops:proposal_create")

    form = WorkshopForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        workshop = form.save(commit=False)
        workshop.created_by = request.user
        workshop.save()
        messages.success(request, f"Workshop '{workshop.title}' was created.")
        return redirect(workshop)
    if request.method == "POST":
        messages.error(request, "Please correct the errors below.")
    return render(request, "workshops/workshop_form.html", {"form": form, "mode": "create"})


@app_login_required
def workshop_update(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not can_manage(request.user, workshop):
        messages.error(request, "You can only edit workshops that you created.")
        return redirect(workshop)
    form = WorkshopForm(request.POST or None, instance=workshop)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Workshop '{workshop.title}' was updated.")
        return redirect(workshop)
    if request.method == "POST":
        messages.error(request, "Please correct the errors below.")
    return render(request, "workshops/workshop_form.html", {"form": form, "mode": "edit", "workshop": workshop})


@app_login_required
def workshop_delete(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not can_manage(request.user, workshop):
        messages.error(request, "You can only delete workshops that you created.")
        return redirect(workshop)
    if request.method == "POST":
        title = workshop.title
        workshop.delete()
        messages.success(request, f"Workshop '{title}' was deleted.")
        return redirect("workshops:workshop_list")
    return render(request, "workshops/workshop_confirm_delete.html", {"workshop": workshop})


# ---------------------------------------------------------------- proposals
@app_login_required
def proposal_create(request):
    form = WorkshopProposalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        proposal = form.save(commit=False)
        proposal.submitted_by = request.user
        proposal.save()
        messages.success(request, "Thank you! Your proposal was submitted and is awaiting review.")
        return redirect("workshops:proposal_list")
    if request.method == "POST":
        messages.error(request, "Your proposal has errors. Please fix them and submit again.")
    return render(request, "workshops/proposal_form.html", {"form": form})


@app_login_required
def proposal_list(request):
    proposals = WorkshopProposal.objects.select_related("submitted_by")
    if not request.user.is_staff:
        proposals = proposals.filter(submitted_by=request.user)
    return render(request, "workshops/proposal_list.html", {"proposals": proposals})


# ---------------------------------------------------------------- accounts
def signup(request):
    if request.user.is_authenticated:
        return redirect("workshops:home")
    form = SignupForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.username}! Your account has been created.")
        return redirect("workshops:home")
    if request.method == "POST":
        messages.error(request, "Sign-up failed. Please check the highlighted fields.")
    return render(request, "workshops/registration/signup.html", {"form": form})


@app_login_required
def profile(request):
    my_workshops = Workshop.objects.filter(created_by=request.user)
    return render(request, "workshops/registration/profile.html", {"my_workshops": my_workshops})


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
            return redirect("workshops:profile")
        messages.error(request, "Please correct the errors below.")
    return render(request, "workshops/registration/profile_edit.html", {"user_form": user_form, "profile_form": profile_form})
