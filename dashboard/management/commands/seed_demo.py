from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from accounts.models import User
from dashboard.models import ClassGroup, AttendanceRecord, Assessment, AssessmentMark
from fees.models import FeeItem, Invoice, Payment

class Command(BaseCommand):
    help='Create or refresh a small fictional ThutoHub demonstration school.'
    def handle(self,*args,**options):
        password='ThutoHubDemo2026!'
        def user(username,role,**fields):
            obj,created=User.objects.get_or_create(username=username,defaults={'role':role,**fields})
            if created: obj.set_password(password); obj.save()
            return obj
        admin=user('demo_admin','admin',first_name='Demo',last_name='Administrator',email='admin@example.test')
        teacher=user('demo_teacher','teacher',first_name='Amina',last_name='Dlamini',email='teacher@example.test')
        parent=user('demo_parent','parent',first_name='Lerato',last_name='Mokoena',email='parent@example.test')
        learner=user('demo_learner','learner',first_name='Neo',last_name='Mokoena',email='learner@example.test',grade='grade_5')
        parent.children.add(learner)
        group,_=ClassGroup.objects.get_or_create(name='Demo Grade 5',year=date.today().year,defaults={'grade':'grade_5','class_teacher':teacher})
        group.class_teacher=teacher;group.learners.add(learner);group.save()
        AttendanceRecord.objects.get_or_create(class_group=group,learner=learner,date=date.today(),defaults={'status':'present','marked_by':teacher})
        assessment,_=Assessment.objects.get_or_create(class_group=group,subject='Mathematics',title='Number skills',term=1,date=date.today(),defaults={'max_mark':Decimal('20'),'created_by':teacher})
        AssessmentMark.objects.get_or_create(assessment=assessment,learner=learner,defaults={'mark':Decimal('17')})
        school_fees,_=FeeItem.objects.get_or_create(name='Monthly school fees',grade='grade_5',defaults={'amount':Decimal('1200.00'),'description':'Monthly tuition and school costs'})
        aftercare,_=FeeItem.objects.get_or_create(name='Aftercare',grade='grade_5',defaults={'amount':Decimal('450.00'),'description':'Monthly after-school care'})
        period=date.today().replace(day=1)
        invoices=[]
        for item in (school_fees,aftercare):
            invoice,_=Invoice.objects.get_or_create(learner=learner,fee_item=item,period=period,defaults={'description':item.name,'amount':item.amount,'due_date':period.replace(day=14)})
            invoices.append(invoice)
        paid_invoice=invoices[0]
        if not paid_invoice.payments.exists():
            Payment.objects.create(invoice=paid_invoice,amount=min(paid_invoice.amount,Decimal('700.00')),method='eft',paid_at=date.today(),reference='DEMO-EFT-001',received_by=admin)
        self.stdout.write(self.style.SUCCESS('Demo school data ready. Demo logins: demo_admin, demo_teacher, demo_parent, demo_learner; password: '+password))
