from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
class ResourcePermissionTests(TestCase):
 def test_only_teacher_or_admin_can_upload(self):
  parent=User.objects.create_user('parentx',password='StrongPass!2026',role='parent')
  self.client.force_login(parent);self.assertEqual(self.client.get(reverse('resources:upload')).status_code,403)
  teacher=User.objects.create_user('teacherx',password='StrongPass!2026',role='teacher')
  self.client.force_login(teacher);self.assertEqual(self.client.get(reverse('resources:upload')).status_code,200)
