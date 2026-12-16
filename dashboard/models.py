from django.conf import settings
from django.db import models
from accounts.models import User

class ClassGroup(models.Model):
    name=models.CharField(max_length=100)
    grade=models.CharField(max_length=20,choices=User.GRADE_CHOICES)
    year=models.PositiveSmallIntegerField()
    class_teacher=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='teaching_classes',limit_choices_to={'role':'teacher'})
    learners=models.ManyToManyField(settings.AUTH_USER_MODEL,blank=True,related_name='school_classes',limit_choices_to={'role':'learner'})
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['year','grade','name']
        constraints=[models.UniqueConstraint(fields=['name','year'],name='unique_class_group_year')]
    def __str__(self): return f'{self.name} ({self.year})'

class AttendanceRecord(models.Model):
    STATUS_CHOICES=[('present','Present'),('absent','Absent'),('late','Late')]
    class_group=models.ForeignKey(ClassGroup,on_delete=models.CASCADE,related_name='attendance_records')
    learner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='attendance_records',limit_choices_to={'role':'learner'})
    date=models.DateField()
    status=models.CharField(max_length=10,choices=STATUS_CHOICES)
    marked_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,related_name='marked_attendance')
    class Meta:
        ordering=['-date']
        constraints=[models.UniqueConstraint(fields=['class_group','learner','date'],name='unique_daily_class_attendance')]
    def __str__(self): return f'{self.learner} {self.date}: {self.status}'

class Assessment(models.Model):
    TERM_CHOICES=[(1,'Term 1'),(2,'Term 2'),(3,'Term 3'),(4,'Term 4')]
    class_group=models.ForeignKey(ClassGroup,on_delete=models.CASCADE,related_name='assessments')
    subject=models.CharField(max_length=100)
    title=models.CharField(max_length=150)
    term=models.PositiveSmallIntegerField(choices=TERM_CHOICES)
    date=models.DateField()
    max_mark=models.DecimalField(max_digits=7,decimal_places=2)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,related_name='assessments_created')
    class Meta: ordering=['term','date','subject']
    def __str__(self): return f'{self.title} - {self.subject} (Term {self.term})'

class AssessmentMark(models.Model):
    assessment=models.ForeignKey(Assessment,on_delete=models.CASCADE,related_name='marks')
    learner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='assessment_marks',limit_choices_to={'role':'learner'})
    mark=models.DecimalField(max_digits=7,decimal_places=2)
    feedback=models.CharField(max_length=300,blank=True)
    class Meta: constraints=[models.UniqueConstraint(fields=['assessment','learner'],name='unique_learner_assessment_mark')]
    @property
    def percentage(self):
        return (self.mark / self.assessment.max_mark * 100) if self.assessment.max_mark else 0
    def __str__(self): return f'{self.learner}: {self.mark}/{self.assessment.max_mark}'


class TermReportComment(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="term_report_comments", limit_choices_to={"role": "learner"})
    year = models.PositiveSmallIntegerField()
    term = models.PositiveSmallIntegerField(choices=Assessment.TERM_CHOICES)
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="term_comments_written")
    comment = models.TextField(max_length=1500)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-year", "term"]
        constraints = [models.UniqueConstraint(fields=["learner", "year", "term"], name="unique_learner_report_term_comment")]

    def __str__(self):
        return f"{self.learner} — Term {self.term}, {self.year}"
