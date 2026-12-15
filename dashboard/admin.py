from django.contrib import admin
from .models import ClassGroup, AttendanceRecord, Assessment, AssessmentMark
@admin.register(ClassGroup)
class ClassGroupAdmin(admin.ModelAdmin):
    list_display=('name','grade','year','class_teacher')
    list_filter=('grade','year')
    filter_horizontal=('learners',)
@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin): list_display=('class_group','learner','date','status','marked_by'); list_filter=('date','status','class_group')
@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin): list_display=('title','class_group','subject','term','date'); list_filter=('term','subject','class_group')
@admin.register(AssessmentMark)
class MarkAdmin(admin.ModelAdmin): list_display=('assessment','learner','mark')
