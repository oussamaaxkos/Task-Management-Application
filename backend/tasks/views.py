from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required

from .forms import TaskForm
from .models import Task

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

