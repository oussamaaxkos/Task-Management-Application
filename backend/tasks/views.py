from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required

from .forms import TaskForm
from .models import Task

from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404

from django.contrib import messages
from django.contrib.auth import get_user_model

from .models import Invitation

# Create your views here.

@login_required(login_url="/admin/login/")
def dashboard(request):
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.owner = request.user
            task.save()
            return redirect("dashboard")

    else:
        form = TaskForm()

    tasks = Task.objects.filter(owner=request.user)
    invitations = request.user.invitations.filter(accepted=False).select_related("task__owner")
    return render(request, "dashboard.html", {"tasks":tasks, "form":form, "invitations": invitations})


@login_required(login_url="/admin/login/")
@require_POST
def update_status(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    status = request.POST.get("status")
    if status in dict(Task.STATUS_CHOICES):
        task.status = status
        task.save()
    return redirect("dashboard")

@login_required
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    task.delete()
    return redirect("dashboard")


@login_required
@require_POST
def invite(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    username = request.POST.get("username", "").strip()
    user = get_user_model().objects.filter(username=username).first()

    if user is None:
        messages.error(request, "No user has this username.")
    elif user == request.user:
        messages.error(request, "You can't invite yourself.")
    else:
        _, created = Invitation.objects.get_or_create(task=task, invited_user=user)
        if created:
            messages.success(request, f"Invitation sent to {user.username}.")
        else:
            messages.error(request, f"{user.username} is already invited.")
    return redirect("dashboard")

@login_required
@require_POST
def respond_invitation(request, invitation_id):
    invitation = get_object_or_404(Invitation, id=invitation_id, invited_user=request.user)
    if request.POST.get("action") == "accept":
        invitation.accepted = True
        invitation.save()
        messages.success(request, "Invitation accepted.")
    else:
        invitation.delete()
        messages.success(request, "Invitation declined.")
    return redirect("dashboard")