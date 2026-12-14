import re

from django import forms


def makeLabel(fieldName):
    return re.sub(r"([A-Z])", r" \1", fieldName).capitalize()


class StaffForm(forms.ModelForm):
    def __init__(self, *args, canPublish=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not canPublish:
            self.fields.pop("status", None)
        for fieldName, field in self.fields.items():
            field.label = makeLabel(fieldName)
            if isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
            elif isinstance(field, forms.DateField):
                field.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
