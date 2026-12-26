from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required

from .forms import TaskForm
from .models import Task

from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404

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
    return render(request, "dashboard.html", {"tasks":tasks, "form":form})


@login_required(login_url="/admin/login/")
@require_POST
def update_status(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    status = request.POST.get("status")
    if status in dict(Task.STATUS_CHOICES):
        task.status = status
        task.save()
    return redirect("dashboard")

@login_required(login_url="/admin/login/")
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    task.delete()
    return redirect("dashboard")

