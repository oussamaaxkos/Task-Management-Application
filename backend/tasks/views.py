from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from .models import Task

# Create your views here.

@login_required(login_url="/admin/login/")
def dashboard(request):
    tasks = Task.objects.filter(owner=request.user)
    return render(request, "dashboard.html", {"tasks": tasks})

