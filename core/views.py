from django.contrib import messages
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from .forms import DemoRequestForm
@require_http_methods(['GET','POST'])
def home(request):
    form=DemoRequestForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Thanks. Your demo request has been received.'); return redirect('core:home')
    if request.method=='POST': messages.error(request,'Please check the form and try again.')
    return render(request,'core/home.html',{'form':form})
def privacy(request): return render(request,'core/privacy.html')
