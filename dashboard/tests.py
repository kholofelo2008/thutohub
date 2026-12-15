from datetime import date
from decimal import Decimal
from django.test import TestCase,Client
from django.urls import reverse
from accounts.models import User
from .models import ClassGroup,AttendanceRecord,Assessment,AssessmentMark

class DashboardAccessTests(TestCase):
 def setUp(self):
  self.admin=User.objects.create_user('admin1',password='StrongPass!2026',role='admin')
  self.teacher=User.objects.create_user('teach1',password='StrongPass!2026',role='teacher')
  self.parent=User.objects.create_user('parent1',password='StrongPass!2026',role='parent')
  self.learner=User.objects.create_user('learn1',password='StrongPass!2026',role='learner',grade='grade_5')
  self.group=ClassGroup.objects.create(name='5A',grade='grade_5',year=2026,class_teacher=self.teacher);self.group.learners.add(self.learner);self.parent.children.add(self.learner)
 def test_each_dashboard_loads_for_its_role(self):
  for user,path in [(self.admin,'dashboard:admin_dashboard'),(self.teacher,'dashboard:teacher'),(self.parent,'dashboard:parent'),(self.learner,'dashboard:learner')]:
   self.client.force_login(user);self.assertEqual(self.client.get(reverse(path)).status_code,200)
 def test_dashboards_require_login_and_role(self):
  self.assertEqual(self.client.get(reverse('dashboard:learner')).status_code,302)
  self.client.force_login(self.parent);self.assertEqual(self.client.get(reverse('dashboard:teacher')).status_code,403)
 def test_dashboard_router_sends_parent_to_parent_dashboard(self):
  self.client.force_login(self.parent);self.assertRedirects(self.client.get(reverse('dashboard:home')),reverse('dashboard:parent'))
 def test_attendance_and_marks_are_teacher_scoped(self):
  self.client.force_login(self.teacher);self.assertEqual(self.client.get(reverse('dashboard:attendance',args=[self.group.pk])).status_code,200)
  record=AttendanceRecord.objects.create(class_group=self.group,learner=self.learner,date=date.today(),status='late',marked_by=self.teacher)
  assessment=Assessment.objects.create(class_group=self.group,subject='Maths',title='Quiz',term=1,date=date.today(),max_mark=Decimal('10'),created_by=self.teacher)
  mark=AssessmentMark.objects.create(assessment=assessment,learner=self.learner,mark=Decimal('8'))
  self.assertEqual(record.status,'late');self.assertEqual(mark.mark,Decimal('8'))
  other=User.objects.create_user('teach2',password='StrongPass!2026',role='teacher');self.client.force_login(other)
  self.assertEqual(self.client.get(reverse('dashboard:attendance',args=[self.group.pk])).status_code,403)
 def test_parent_sees_linked_child_report_only(self):
  self.client.force_login(self.parent);self.assertEqual(self.client.get(reverse('dashboard:term_report',args=[self.learner.pk])).status_code,200)
  stranger=User.objects.create_user('parent2',password='StrongPass!2026',role='parent');self.client.force_login(stranger)
  self.assertEqual(self.client.get(reverse('dashboard:term_report',args=[self.learner.pk])).status_code,403)
