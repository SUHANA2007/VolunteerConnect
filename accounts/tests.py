
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User

from .models import UserProfile, Event, Shift, ShiftSignup, AuditLog
from .forms import EventForm, ShiftForm


class VolunteerConnectTests(TestCase):

    def setUp(self):
        self.volunteer = User.objects.create_user(
            username='volunteer',
            password='testpass123'
        )
        UserProfile.objects.create(
            user=self.volunteer,
            role='VOLUNTEER'
        )

        self.organizer = User.objects.create_user(
            username='organizer',
            password='testpass123'
        )
        UserProfile.objects.create(
            user=self.organizer,
            role='ORGANIZER'
        )

        self.zone_lead = User.objects.create_user(
            username='zonelead',
            password='testpass123'
        )
        UserProfile.objects.create(
            user=self.zone_lead,
            role='ZONE_LEAD'
        )

        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='testpass123'
        )

        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(hours=5)

        self.event = Event.objects.create(
            title='Community Cleaning',
            description='Cleaning event',
            location='Main Park',
            start_date=start,
            end_date=end,
            created_by=self.organizer
        )

        self.shift = Shift.objects.create(
            event=self.event,
            title='Morning Cleaning',
            zone='Main Park',
            start_time=start,
            end_time=start + timedelta(hours=2),
            capacity=2
        )

    def test_01_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_02_volunteer_can_open_dashboard(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_03_available_shifts_page_loads(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.get(reverse('available_shifts'))
        self.assertEqual(response.status_code, 200)

    def test_04_my_shifts_page_loads(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.get(reverse('my_shifts'))
        self.assertEqual(response.status_code, 200)

    def test_05_volunteer_can_signup(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.post(
            reverse('signup_for_shift', args=[self.shift.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            ShiftSignup.objects.filter(
                volunteer=self.volunteer,
                shift=self.shift,
                status='CONFIRMED'
            ).exists()
        )

    def test_06_signup_creates_accepted_audit_log(self):
        self.client.login(username='volunteer', password='testpass123')
        self.client.post(
            reverse('signup_for_shift', args=[self.shift.id])
        )
        self.assertTrue(
            AuditLog.objects.filter(
                user=self.volunteer,
                shift=self.shift,
                action='ACCEPTED'
            ).exists()
        )

    def test_07_duplicate_signup_is_rejected(self):
        self.client.login(username='volunteer', password='testpass123')
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))

        self.assertEqual(
            ShiftSignup.objects.filter(
                volunteer=self.volunteer,
                shift=self.shift,
                status='CONFIRMED'
            ).count(),
            1
        )

    def test_08_duplicate_signup_creates_rejected_log(self):
        self.client.login(username='volunteer', password='testpass123')
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))

        self.assertTrue(
            AuditLog.objects.filter(
                user=self.volunteer,
                shift=self.shift,
                action='REJECTED'
            ).exists()
        )

    def test_09_overlapping_signup_is_rejected(self):
        second_shift = Shift.objects.create(
            event=self.event,
            title='Second Shift',
            zone='Main Park',
            start_time=self.shift.start_time + timedelta(minutes=30),
            end_time=self.shift.end_time + timedelta(hours=1),
            capacity=5
        )

        self.client.login(username='volunteer', password='testpass123')
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))
        self.client.post(reverse('signup_for_shift', args=[second_shift.id]))

        self.assertFalse(
            ShiftSignup.objects.filter(
                volunteer=self.volunteer,
                shift=second_shift,
                status='CONFIRMED'
            ).exists()
        )

    def test_10_full_shift_rejects_signup(self):
        self.shift.capacity = 1
        self.shift.save()

        ShiftSignup.objects.create(
            volunteer=self.organizer,
            shift=self.shift
        )

        self.client.login(username='volunteer', password='testpass123')
        self.client.post(reverse('signup_for_shift', args=[self.shift.id]))

        self.assertFalse(
            ShiftSignup.objects.filter(
                volunteer=self.volunteer,
                shift=self.shift,
                status='CONFIRMED'
            ).exists()
        )

    def test_11_cancel_signup(self):
        signup = ShiftSignup.objects.create(
            volunteer=self.volunteer,
            shift=self.shift
        )

        self.client.login(username='volunteer', password='testpass123')
        response = self.client.post(
            reverse('cancel_signup', args=[signup.id])
        )

        signup.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(signup.status, 'CANCELLED')

    def test_12_cancel_creates_audit_log(self):
        signup = ShiftSignup.objects.create(
            volunteer=self.volunteer,
            shift=self.shift
        )

        self.client.login(username='volunteer', password='testpass123')
        self.client.post(reverse('cancel_signup', args=[signup.id]))

        self.assertTrue(
            AuditLog.objects.filter(
                user=self.volunteer,
                shift=self.shift,
                action='CANCELLED'
            ).exists()
        )

    def test_13_volunteer_cannot_create_event(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.get(reverse('create_event'))
        self.assertEqual(response.status_code, 403)

    def test_14_organizer_can_open_create_event(self):
        self.client.login(username='organizer', password='testpass123')
        response = self.client.get(reverse('create_event'))
        self.assertEqual(response.status_code, 200)

    def test_15_zone_lead_can_open_create_shift(self):
        self.client.login(username='zonelead', password='testpass123')
        response = self.client.get(reverse('create_shift'))
        self.assertEqual(response.status_code, 200)

    def test_16_volunteer_cannot_create_shift(self):
        self.client.login(username='volunteer', password='testpass123')
        response = self.client.get(reverse('create_shift'))
        self.assertEqual(response.status_code, 403)

    def test_17_event_form_rejects_wrong_dates(self):
        start = timezone.now() + timedelta(days=5)

        form = EventForm(data={
            'title': 'Test Event',
            'description': 'Test description',
            'location': 'Main Park',
            'start_date': start.strftime('%Y-%m-%d %H:%M:%S'),
            'end_date': (start - timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S'),
        })

        self.assertFalse(form.is_valid())
        self.assertIn('end_date', form.errors)

    def test_18_shift_form_rejects_end_before_start(self):
        form = ShiftForm(data={
            'event': self.event.id,
            'title': 'Invalid Shift',
            'zone': 'Main Park',
            'start_time': self.shift.start_time.strftime('%Y-%m-%dT%H:%M'),
            'end_time': (self.shift.start_time - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
            'capacity': 2,
        })

        self.assertFalse(form.is_valid())
        self.assertIn('end_time', form.errors)

    def test_19_shift_form_rejects_zero_capacity(self):
        form = ShiftForm(data={
            'event': self.event.id,
            'title': 'Invalid Capacity Shift',
            'zone': 'Main Park',
            'start_time': self.shift.start_time.strftime('%Y-%m-%dT%H:%M'),
            'end_time': self.shift.end_time.strftime('%Y-%m-%dT%H:%M'),
            'capacity': 0,
        })

        self.assertFalse(form.is_valid())
        self.assertIn('capacity', form.errors)
