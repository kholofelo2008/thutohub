from django.db import models

class DemoRequest(models.Model):
    school_name=models.CharField(max_length=180)
    contact_name=models.CharField(max_length=120)
    email=models.EmailField()
    phone=models.CharField(max_length=30,blank=True)
    message=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return f'{self.school_name} — {self.contact_name}'
