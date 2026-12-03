from django.contrib import admin
from .models import UserProfile, Event, Shift, ShiftSignup, AuditLog

admin.site.register(UserProfile)
admin.site.register(Event)
admin.site.register(Shift)
admin.site.register(ShiftSignup)
admin.site.register(AuditLog)