
from django import forms
from .models import Event, Shift


class EventForm(forms.ModelForm):

    class Meta:
        model = Event
        fields = [
            'title',
            'description',
            'location',
            'start_date',
            'end_date',
        ]

    def clean(self):
        cleaned_data = super().clean()

        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date:
            if end_date <= start_date:
                self.add_error(
                    'end_date',
                    'End date must be after the start date.'
                )

        return cleaned_data


class ShiftForm(forms.ModelForm):

    start_time = forms.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M'
        )
    )

    end_time = forms.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M'
        )
    )

    class Meta:
        model = Shift
        fields = [
            'event',
            'title',
            'zone',
            'start_time',
            'end_time',
            'capacity',
        ]

    def clean(self):
        cleaned_data = super().clean()

        event = cleaned_data.get('event')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        capacity = cleaned_data.get('capacity')

        if start_time and end_time:
            if end_time <= start_time:
                self.add_error(
                    'end_time',
                    'End time must be after the start time.'
                )

        if capacity is not None and capacity <= 0:
            self.add_error(
                'capacity',
                'Capacity must be greater than zero.'
            )

        if event and start_time and end_time:
            if start_time < event.start_date:
                self.add_error(
                    'start_time',
                    'Shift cannot start before the event.'
                )

            if end_time > event.end_date:
                self.add_error(
                    'end_time',
                    'Shift cannot end after the event.'
                )

        return cleaned_data
