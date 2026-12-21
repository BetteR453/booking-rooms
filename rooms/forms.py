from django import forms
from .models import Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'capacity', 'equipment', 'floor', 'photo', 'description']
        widgets = {
            'equipment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Проектор, доска, микрофон...'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Расположение, особенности, правила'}),
            'name': forms.TextInput(attrs={'placeholder': 'Например: Конференц-зал №1'}),
            'capacity': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = css
