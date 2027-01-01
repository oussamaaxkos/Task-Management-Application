from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.models import Profile

from .forms import TaskForm
from .models import Invitation, Message, Task
from .notifications import notify_task_status_changed


def visible_tasks(user):
    """Tasks the user owns, plus tasks whose invitation they accepted."""
    shared = Invitation.objects.filter(invited_user=user, accepted=True).values("task_id")
    return Task.objects.filter(Q(owner=user) | Q(id__in=shared))


@login_required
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

    tasks = (
        visible_tasks(request.user)
        .select_related("owner")
        .prefetch_related("invitations__invited_user")
    )
    invitations = request.user.invitations.filter(accepted=False).select_related("task__owner")
    return render(request, "dashboard.html", {"tasks": tasks, "form": form, "invitations": invitations})


@login_required
@require_POST
def update_status(request, task_id):
    task = get_object_or_404(visible_tasks(request.user), id=task_id)
    status = request.POST.get("status")
    if status in dict(Task.STATUS_CHOICES) and status != task.status:
        task.status = status
        task.save()
        notify_task_status_changed(task, request.user, status)
    return redirect("dashboard")


@login_required
@require_GET
def notification_list(request):
    notifications = request.user.task_notifications.all()[:20]
    return JsonResponse(
        {
            "notifications": [
                {
                    "id": notification.id,
                    "message": notification.message,
                    "created_at": notification.created_at.strftime("%d %b %H:%M"),
                    "is_read": notification.is_read,
                }
                for notification in notifications
            ],
            "unread_count": request.user.task_notifications.filter(is_read=False).count(),
        }
    )


@login_required
@require_POST
def mark_notifications_read(request):
    request.user.task_notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({"unread_count": 0})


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


@login_required
def user_photo(request, user_id):
    """A photo is visible to its owner and to people who share a task with them."""
    if user_id != request.user.id:
        mine = visible_tasks(request.user).values("id")
        theirs = visible_tasks(user_id).values("id")
        if not Task.objects.filter(id__in=mine).filter(id__in=theirs).exists():
            raise Http404
    profile = Profile.objects.filter(user_id=user_id).first()
    if not profile or not profile.photo:
        raise Http404
    response = FileResponse(profile.photo.open("rb"))
    response["Cache-Control"] = "private, no-store"
    return response


def message_data(message):
    return {
        "id": message.id,
        "author": message.author.username,
        "text": message.text,
        "time": message.created_at.strftime("%d %b %H:%M"),
    }


@login_required
def chat(request, task_id):
    # Only the owner and members who accepted can open the chat
    task = get_object_or_404(visible_tasks(request.user), id=task_id)
    if request.method == "POST":
        text = request.POST.get("text", "").strip()[:1000]
        if text:
            Message.objects.create(task=task, author=request.user, text=text)
        return redirect("chat", task_id=task.id)
    latest = task.messages.select_related("author").order_by("-id")[:100]
    history = [message_data(m) for m in reversed(latest)]
    return render(request, "chat.html", {"task": task, "history": history})


@login_required
def chat_messages(request, task_id):
    task = get_object_or_404(visible_tasks(request.user), id=task_id)
    after = request.GET.get("after", "0")
    after = int(after) if after.isdecimal() else 0
    new = task.messages.filter(id__gt=after).select_related("author")[:100]
    return JsonResponse({"messages": [message_data(m) for m in new]})