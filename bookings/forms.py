from django import forms
from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'date', 'start_time', 'end_time', 'topic', 'host', 'participants', 'description', 'recurring_weekly']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'topic': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Кратко: тема совещания / мероприятия'}),
            'host': forms.TextInput(attrs={'placeholder': 'Кто организует (ФИО / отдел)'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Подробности, повестка, участники'}),
            'participants': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = css
