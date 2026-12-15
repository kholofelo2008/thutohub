from django import forms
from .models import DemoRequest
class DemoRequestForm(forms.ModelForm):
    class Meta:
        model=DemoRequest
        fields=['school_name','contact_name','email','phone','message']
        widgets={'message':forms.Textarea(attrs={'rows':3})}
