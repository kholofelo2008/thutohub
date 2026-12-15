from django import forms
from accounts.models import User
from .models import ClassGroup
class ClassGroupForm(forms.ModelForm):
    class Meta:
        model=ClassGroup
        fields=['name','grade','year','class_teacher','learners']
        widgets={'learners':forms.SelectMultiple(attrs={'class':'form-select','size':8})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['class_teacher'].queryset=User.objects.filter(role='teacher').order_by('username')
        self.fields['learners'].queryset=User.objects.filter(role='learner').order_by('username')
class SchoolUserForm(forms.ModelForm):
    password=forms.CharField(widget=forms.PasswordInput)
    role=forms.ChoiceField(choices=[('teacher','Teacher'),('learner','Learner')])
    class Meta:
        model=User
        fields=['username','email','first_name','last_name','role','grade','password']
    def save(self,commit=True):
        user=super().save(commit=False);user.set_password(self.cleaned_data['password'])
        if user.role!='learner': user.grade=None
        if commit:user.save()
        return user
