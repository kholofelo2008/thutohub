from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render

from .forms import SchoolSettingsForm
from .models import SchoolSettings


@login_required
def settings_edit(request):
    if not (request.user.is_superuser or request.user.role == "admin"):
        return HttpResponseForbidden("Only school administrators may change school settings.")
    instance = SchoolSettings.get_solo()
    form = SchoolSettingsForm(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "School settings have been saved.")
        return redirect("school:settings")
    return render(request, "school/settings.html", {"form": form, "school": instance})
