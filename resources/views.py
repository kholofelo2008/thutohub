from django.views.generic import ListView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from .models import Resource
from .forms import ResourceUploadForm

class ResourceListView(LoginRequiredMixin, ListView):
    model = Resource
    template_name = 'resources/list.html'
    context_object_name = 'resources'

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == 'admin' or user.is_superuser:
            return qs
        if user.role == 'teacher':
            grades = user.teaching_classes.values_list('grade', flat=True)
        elif user.role == 'parent':
            grades = user.children.values_list('grade', flat=True)
        else:
            grades = [user.grade] if user.grade else []
        return qs.filter(Q(grade__in=grades) | Q(grade__isnull=True))



class ResourceUploadView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Resource
    form_class = ResourceUploadForm
    template_name = 'resources/upload.html'
    success_url = '/resources/'  # change to reverse_lazy('resources:list') later if needed

    def test_func(self):
        return self.request.user.role in ('teacher', 'admin') or self.request.user.is_superuser

    def form_valid(self, form):
        form.instance.uploaded_by = self.request.user
        return super().form_valid(form)