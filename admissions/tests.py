from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
from .models import AdmissionApplication
class AdmissionDocumentTests(TestCase):
 def test_private_document_is_only_visible_to_owner_or_admin(self):
  parent=User.objects.create_user('parentx',password='StrongPass!2026',role='parent')
  other=User.objects.create_user('otherx',password='StrongPass!2026',role='parent')
  app=AdmissionApplication.objects.create(parent=parent,child_full_name='Test Child',child_gender='other',child_date_of_birth='2015-01-01',child_grade_applied='Grade 5',residential_address='Somewhere',parent_phone='000',birth_certificate=SimpleUploadedFile('birth.txt',b'private'))
  url=reverse('admissions:document',args=[app.pk,'birth_certificate'])
  self.client.force_login(parent);self.assertEqual(self.client.get(url).status_code,200)
  self.client.force_login(other);self.assertEqual(self.client.get(url).status_code,404)
  admin=User.objects.create_user('adminx',password='StrongPass!2026',role='admin');self.client.force_login(admin);self.assertEqual(self.client.get(url).status_code,200)
