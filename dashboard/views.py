from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView
from accounts.models import User
from admissions.models import AdmissionApplication
from school.models import SchoolSettings
from announcements.models import Announcement
from chat.models import Message
from resources.models import Resource
from .models import ClassGroup, AttendanceRecord, AssessmentMark, TermReportComment

class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    role=None
    def test_func(self): return self.request.user.role==self.role or self.request.user.is_superuser
class AdminRequiredMixin(RoleRequiredMixin): role='admin'
class TeacherRequiredMixin(RoleRequiredMixin): role='teacher'
class ParentRequiredMixin(RoleRequiredMixin): role='parent'
class LearnerRequiredMixin(RoleRequiredMixin): role='learner'

class RoleDashboardRedirect(LoginRequiredMixin,TemplateView):
    def get(self,request,*args,**kwargs):
        target={'admin':'dashboard:admin_dashboard','teacher':'dashboard:teacher','parent':'dashboard:parent','learner':'dashboard:learner'}.get(request.user.role,'accounts:login')
        return redirect(target)

class AdminDashboardView(AdminRequiredMixin,TemplateView):
    template_name='dashboard/admin.html'
    def get_context_data(self,**kwargs):
        c=super().get_context_data(**kwargs)
        c.update(total_users=User.objects.count(),total_students=User.objects.filter(role='learner').count(),total_teachers=User.objects.filter(role='teacher').count(),total_parents=User.objects.filter(role='parent').count(),pending_admissions=AdmissionApplication.objects.filter(status='pending').count(),approved_admissions=AdmissionApplication.objects.filter(status='approved').count(),rejected_admissions=AdmissionApplication.objects.filter(status='rejected').count(),total_applications=AdmissionApplication.objects.count(),recent_announcements=Announcement.objects.select_related('author')[:5],recent_resources=Resource.objects.select_related('uploaded_by')[:5],recent_messages=Message.objects.select_related('sender','receiver')[:5],classes=ClassGroup.objects.select_related('class_teacher').prefetch_related('learners'))
        return c

class LearnerDashboardView(LearnerRequiredMixin,TemplateView):
    template_name='dashboard/learner.html'
    def get_context_data(self,**kwargs):
        c=super().get_context_data(**kwargs); u=self.request.user
        classes=ClassGroup.objects.filter(learners=u).prefetch_related('learners'); grades=[g for g in [u.grade,*classes.values_list('grade',flat=True)] if g]
        c['classes']=classes;c['recent_resources']=Resource.objects.filter(Q(grade__in=grades)|Q(grade__isnull=True)).order_by('-created_at')[:5];c['announcements']=visible_announcements(u,grades)[:5];c['attendance_records']=AttendanceRecord.objects.filter(learner=u).select_related('class_group')[:10];c['marks']=AssessmentMark.objects.filter(learner=u).select_related('assessment')[:10];c['unread_messages']=Message.objects.filter(receiver=u,is_read=False).count()
        return c

class TeacherDashboardView(TeacherRequiredMixin,TemplateView):
    template_name='dashboard/teacher.html'
    def get_context_data(self,**kwargs):
        c=super().get_context_data(**kwargs);u=self.request.user
        c['classes']=ClassGroup.objects.filter(class_teacher=u).prefetch_related('learners');c['announcements']=Announcement.objects.filter(author=u,is_active=True)[:5];c['recent_resources']=Resource.objects.filter(uploaded_by=u)[:5];c['unread_messages']=Message.objects.filter(receiver=u,is_read=False).count();c['today_attendance']=AttendanceRecord.objects.filter(class_group__class_teacher=u)
        return c

class ParentDashboardView(ParentRequiredMixin,TemplateView):
    template_name='dashboard/parent.html'
    def get_context_data(self,**kwargs):
        c=super().get_context_data(**kwargs);u=self.request.user;children=u.children.all().prefetch_related('school_classes');c['children']=children
        from fees.services import learner_balance
        c['child_details']=[{'child':ch,'classes':ch.school_classes.all(),'fee_balance':learner_balance(ch),'attendance':AttendanceRecord.objects.filter(learner=ch).select_related('class_group')[:10],'marks':AssessmentMark.objects.filter(learner=ch).select_related('assessment').order_by('-assessment__date')[:10]} for ch in children]
        c['announcements']=visible_announcements(u,[ch.grade for ch in children if ch.grade])[:5];c['applications']=AdmissionApplication.objects.filter(parent=u).order_by('-submitted_at');c['unread_messages']=Message.objects.filter(receiver=u,is_read=False).count();c['latest_resources']=Resource.objects.filter(Q(grade__in=[ch.grade for ch in children if ch.grade])|Q(grade__isnull=True)).order_by('-created_at')[:5]
        return c

def visible_announcements(user,grades=()):
    role={'parent':'parents','learner':'learners','teacher':'teachers','admin':'admins'}.get(user.role)
    qs=Announcement.objects.filter(is_active=True).filter(Q(target_role='all')|Q(target_role=role))
    return qs.filter(Q(grade__in=grades)|Q(grade__isnull=True)).order_by('-created_at') if grades else qs.filter(grade__isnull=True).order_by('-created_at')

from datetime import date
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST
from .models import Assessment

@login_required
@user_passes_test(lambda u: u.role == 'teacher' or u.is_superuser)
def attendance_register(request, class_id):
    group=get_object_or_404(ClassGroup,pk=class_id)
    if not (request.user.is_superuser or group.class_teacher_id==request.user.id): return HttpResponse('Forbidden',status=403)
    chosen_date=request.POST.get('date') if request.method=='POST' else request.GET.get('date')
    chosen_date=chosen_date or date.today().isoformat()
    learner_qs=group.learners.order_by('last_name','first_name','username')
    existing={r.learner_id:r for r in AttendanceRecord.objects.filter(class_group=group,date=chosen_date)}
    learners=[{'learner': learner, 'record': existing.get(learner.pk)} for learner in learner_qs]
    if request.method=='POST':
        for row in learners:
            learner=row['learner']
            status=request.POST.get(f'status_{learner.pk}')
            if status in {'present','absent','late'}:
                AttendanceRecord.objects.update_or_create(class_group=group,learner=learner,date=chosen_date,defaults={'status':status,'marked_by':request.user})
        messages.success(request,'Attendance saved for this date.')
        return redirect('dashboard:attendance',class_id=group.pk)
    return render(request,'dashboard/attendance.html',{'class_group':group,'learners':learners,'records':existing,'chosen_date':chosen_date})

@login_required
@user_passes_test(lambda u: u.role == 'teacher' or u.is_superuser)
def marks_entry(request,class_id):
    group=get_object_or_404(ClassGroup,pk=class_id)
    if not (request.user.is_superuser or group.class_teacher_id==request.user.id): return HttpResponse('Forbidden',status=403)
    learners=group.learners.order_by('last_name','first_name','username')
    if request.method=='POST':
        try:
            assessment=Assessment.objects.create(class_group=group,subject=request.POST['subject'].strip(),title=request.POST['title'].strip(),term=int(request.POST['term']),date=request.POST['date'],max_mark=Decimal(request.POST['max_mark']),created_by=request.user)
            for learner in learners:
                value=request.POST.get(f'mark_{learner.pk}','').strip()
                if value:
                    mark=Decimal(value)
                    if mark<0 or mark>assessment.max_mark: raise ValueError('Marks must be between zero and the assessment maximum.')
                    AssessmentMark.objects.create(assessment=assessment,learner=learner,mark=mark)
            messages.success(request,'Assessment and marks saved.')
            return redirect('dashboard:marks',class_id=group.pk)
        except (KeyError,ValueError,InvalidOperation):
            messages.error(request,'Please enter a valid assessment and marks; marks must not exceed the maximum.')
    return render(request,'dashboard/marks.html',{'class_group':group,'learners':learners,'assessments':Assessment.objects.filter(class_group=group).prefetch_related('marks')})

@login_required
def term_report(request, learner_id):
    learner = get_object_or_404(User, pk=learner_id, role='learner')
    teacher_access = request.user.role == 'teacher' and ClassGroup.objects.filter(class_teacher=request.user, learners=learner).exists()
    allowed = request.user.is_superuser or request.user.role == 'admin' or request.user == learner or (request.user.role == 'parent' and learner.parents.filter(pk=request.user.pk).exists()) or teacher_access
    if not allowed:
        return HttpResponse('Forbidden', status=403)
    try:
        year = int(request.GET.get('year', date.today().year))
        if year < 2000 or year > 2100:
            raise ValueError
    except (TypeError, ValueError):
        year = date.today().year
    term = request.GET.get('term', '1')
    if not term.isdigit() or int(term) not in (1, 2, 3, 4):
        term = '1'
    term_number = int(term)
    marks = AssessmentMark.objects.filter(learner=learner, assessment__date__year=year, assessment__term=term_number).select_related('assessment', 'assessment__class_group').order_by('assessment__subject', 'assessment__date', 'assessment__title')
    comment = TermReportComment.objects.filter(learner=learner, year=year, term=term_number).first()
    attendance_counts = {status: AttendanceRecord.objects.filter(learner=learner, date__year=year, status=status).count() for status in ('present', 'absent', 'late')}
    if request.method == 'POST':
        if not (request.user.is_superuser or request.user.role == 'admin' or teacher_access):
            return HttpResponse('Forbidden', status=403)
        text = request.POST.get('comment', '').strip()
        if len(text) > 1500:
            messages.error(request, 'Teacher comment must be 1,500 characters or fewer.')
        else:
            TermReportComment.objects.update_or_create(
                learner=learner, year=year, term=term_number,
                defaults={'teacher': request.user, 'comment': text},
            )
            messages.success(request, 'Term report comment saved.')
        return redirect(f'{reverse_lazy("dashboard:term_report", args=[learner.pk])}?year={year}&term={term_number}')
    school = SchoolSettings.get_solo()
    if request.GET.get('format') == 'pdf':
        from .report_pdfs import term_report_pdf
        return term_report_pdf(learner, list(marks), attendance_counts, comment, school, year, term_number)
    return render(request, 'dashboard/term_report.html', {
        'learner': learner, 'marks': marks, 'term': str(term_number), 'year': year,
        'comment': comment, 'attendance_counts': attendance_counts,
        'school': school, 'can_edit_comment': request.user.is_superuser or request.user.role == 'admin' or teacher_access,
    })

@login_required
@user_passes_test(lambda u: u.role=='admin' or u.is_superuser)
def import_learners(request):
    if request.method=='POST':
        upload=request.FILES.get('csv_file')
        if not upload or not upload.name.lower().endswith('.csv'):
            messages.error(request,'Choose a CSV file to import.'); return redirect('dashboard:import_learners')
        import csv, io
        reader=csv.DictReader(io.TextIOWrapper(upload.file,encoding='utf-8-sig'))
        created=0; errors=[]
        for line,row in enumerate(reader,start=2):
            username=(row.get('username') or '').strip()
            if not username:
                errors.append(f'Line {line}: username is required.'); continue
            if User.objects.filter(username=username).exists():
                errors.append(f'Line {line}: username {username} already exists.'); continue
            learner=User(username=username,email=(row.get('email') or '').strip(),first_name=(row.get('first_name') or '').strip(),last_name=(row.get('last_name') or '').strip(),role='learner',grade=(row.get('grade') or '').strip() or None)
            learner.set_unusable_password(); learner.save(); created+=1
        messages.success(request,f'Imported {created} learners.')
        for error in errors[:10]: messages.error(request,error)
        return redirect('dashboard:import_learners')
    return render(request,'dashboard/import_learners.html')


@login_required
@user_passes_test(lambda u: u.role=='admin' or u.is_superuser)
def school_manage(request):
    from .forms import ClassGroupForm, SchoolUserForm
    class_form=ClassGroupForm(prefix='class')
    user_form=SchoolUserForm(prefix='user')
    if request.method=='POST' and 'create_class' in request.POST:
        class_form=ClassGroupForm(request.POST,prefix='class')
        if class_form.is_valid(): class_form.save();messages.success(request,'Class saved.');return redirect('dashboard:manage')
    elif request.method=='POST' and 'create_user' in request.POST:
        user_form=SchoolUserForm(request.POST,prefix='user')
        if user_form.is_valid(): user_form.save();messages.success(request,'School account created.');return redirect('dashboard:manage')
    return render(request,'dashboard/manage.html',{'class_form':class_form,'user_form':user_form,'classes':ClassGroup.objects.select_related('class_teacher').prefetch_related('learners')})
