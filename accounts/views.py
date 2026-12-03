
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction, IntegrityError
from django.views.decorators.http import require_POST

from .models import UserProfile, Event, Shift, ShiftSignup, AuditLog
from .forms import EventForm, ShiftForm


# Check organizer, administrator or zone lead permission
def organizer_required(user):
    if user.is_superuser:
        return True

    return UserProfile.objects.filter(
        user=user,
        role__in=['ORGANIZER', 'ADMIN', 'ZONE_LEAD']
    ).exists()


# Volunteer Registration
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()

            UserProfile.objects.create(
                user=user,
                role='VOLUNTEER'
            )

            messages.success(
                request,
                'Registration successful!'
            )
            return redirect('login')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


# User Login
def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


# User Logout
@login_required
def user_logout(request):
    logout(request)
    return redirect('login')


# Dashboard
@login_required
def dashboard(request):
    can_manage = organizer_required(request.user)

    return render(request, 'dashboard.html', {
        'can_manage': can_manage
    })


# Display Available Shifts
@login_required
def available_shifts(request):
    shifts = Shift.objects.select_related('event').all()

    return render(
        request,
        'available_shifts.html',
        {'shifts': shifts}
    )


# Volunteer Signup with Audit Logging
@login_required
@require_POST
def signup_for_shift(request, shift_id):
    shift = get_object_or_404(Shift, id=shift_id)

    try:
        with transaction.atomic():

            # Check duplicate signup
            if ShiftSignup.objects.filter(
                volunteer=request.user,
                shift=shift,
                status='CONFIRMED'
            ).exists():

                AuditLog.objects.create(
                    user=request.user,
                    shift=shift,
                    action='REJECTED',
                    reason='Volunteer already joined this shift.'
                )

                messages.warning(
                    request,
                    'You already joined this shift.'
                )

            else:
                # Check overlapping shifts
                overlapping = ShiftSignup.objects.filter(
                    volunteer=request.user,
                    status='CONFIRMED',
                    shift__start_time__lt=shift.end_time,
                    shift__end_time__gt=shift.start_time
                ).exists()

                if overlapping:

                    AuditLog.objects.create(
                        user=request.user,
                        shift=shift,
                        action='REJECTED',
                        reason='Another confirmed shift overlaps this time.'
                    )

                    messages.error(
                        request,
                        'You have another shift at this time.'
                    )

                else:
                    # Check shift capacity
                    signup_count = ShiftSignup.objects.filter(
                        shift=shift,
                        status='CONFIRMED'
                    ).count()

                    if signup_count >= shift.capacity:

                        AuditLog.objects.create(
                            user=request.user,
                            shift=shift,
                            action='REJECTED',
                            reason='Shift capacity is full.'
                        )

                        messages.error(
                            request,
                            'This shift is full.'
                        )

                    else:
                        ShiftSignup.objects.create(
                            volunteer=request.user,
                            shift=shift
                        )

                        AuditLog.objects.create(
                            user=request.user,
                            shift=shift,
                            action='ACCEPTED',
                            reason='Signup successful.'
                        )

                        messages.success(
                            request,
                            'Successfully joined the shift!'
                        )

    except IntegrityError:
        AuditLog.objects.create(
            user=request.user,
            shift=shift,
            action='REJECTED',
            reason='Duplicate signup prevented by database constraint.'
        )

        messages.warning(
            request,
            'You already joined this shift.'
        )

    return redirect('available_shifts')


# My Registered Shifts
@login_required
def my_shifts(request):
    my_signups = ShiftSignup.objects.filter(
        volunteer=request.user,
        status='CONFIRMED'
    ).select_related('shift', 'shift__event')

    return render(
        request,
        'my_shifts.html',
        {'my_signups': my_signups}
    )


# Cancel Shift with Audit Logging
@login_required
@require_POST
def cancel_signup(request, signup_id):
    signup = get_object_or_404(
        ShiftSignup,
        id=signup_id,
        volunteer=request.user,
        status='CONFIRMED'
    )

    with transaction.atomic():
        signup.status = 'CANCELLED'
        signup.save()

        AuditLog.objects.create(
            user=request.user,
            shift=signup.shift,
            action='CANCELLED',
            reason='Volunteer cancelled the shift.'
        )

    messages.success(
        request,
        'Your shift has been cancelled.'
    )

    return redirect('my_shifts')


# Create Event (Organizer/Admin/Zone Lead)
@login_required
def create_event(request):
    if not organizer_required(request.user):
        raise PermissionDenied

    if request.method == 'POST':
        form = EventForm(request.POST)

        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()

            messages.success(
                request,
                'Event created successfully!'
            )

            return redirect('available_shifts')
    else:
        form = EventForm()

    return render(
        request,
        'create_event.html',
        {'form': form}
    )


# Create Shift (Organizer/Admin/Zone Lead)
@login_required
def create_shift(request):
    if not organizer_required(request.user):
        raise PermissionDenied

    if request.method == 'POST':
        form = ShiftForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Shift created successfully!'
            )

            return redirect('available_shifts')
    else:
        form = ShiftForm()

    return render(
        request,
        'create_shift.html',
        {'form': form}
    )
