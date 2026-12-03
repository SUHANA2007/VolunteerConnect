
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('VOLUNTEER', 'Volunteer'),
        ('ORGANIZER', 'Organizer'),
        ('ZONE_LEAD', 'Zone Lead'),
        ('ADMIN', 'Administrator'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='VOLUNTEER'
    )

    def __str__(self):
        return self.user.username


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_events'
    )

    def __str__(self):
        return self.title


class Shift(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='shifts'
    )
    title = models.CharField(max_length=200)
    zone = models.CharField(max_length=100)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.title


class ShiftSignup(models.Model):
    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
    ]

    volunteer = models.ForeignKey(User, on_delete=models.CASCADE)
    shift = models.ForeignKey(
        Shift,
        on_delete=models.CASCADE,
        related_name='signups'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='CONFIRMED'
    )
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['volunteer', 'shift'],
                condition=models.Q(status='CONFIRMED'),
                name='unique_confirmed_volunteer_shift'
            )
        ]

    def __str__(self):
        return f"{self.volunteer.username} - {self.shift.title}"


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    shift = models.ForeignKey(
        Shift,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )
    reason = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.action}"
