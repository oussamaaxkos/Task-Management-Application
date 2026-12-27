from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404

from .forms import ProfileForm
from .models import Profile

def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "register.html", {"form": form})

@login_required
def profile(request):
    obj, _ = Profile.objects.get_or_create(user=request.user)
    old = obj.photo.name
    form = ProfileForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        if old and old != obj.photo.name:
            obj.photo.storage.delete(old)
        return redirect("profile")
    return render(request, "profile.html", {"form": form, "has_photo": bool(old)})


@login_required
def profile_photo(request):
    obj = Profile.objects.filter(user=request.user).first()
    if not obj or not obj.photo:
        raise Http404
    response = FileResponse(obj.photo.open("rb"))
    response["Cache-Control"] = "private, no-store"
    return response
