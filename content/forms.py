import re

from django import forms
from django.core.exceptions import ValidationError

MAX_IMAGE_MEGABYTES = 4


def makeLabel(fieldName):
    return re.sub(r"([A-Z])", r" \1", fieldName).capitalize()


def validateImageSize(imageFile):
    if imageFile.size > MAX_IMAGE_MEGABYTES * 1024 * 1024:
        raise ValidationError(f"Choose an image smaller than {MAX_IMAGE_MEGABYTES} MB.")


class StaffForm(forms.ModelForm):
    def __init__(self, *args, canPublish=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not canPublish:
            self.fields.pop("status", None)
        for fieldName, field in self.fields.items():
            field.label = makeLabel(fieldName)
            if isinstance(field, forms.ImageField):
                field.help_text = f"JPG or PNG, up to {MAX_IMAGE_MEGABYTES} MB."
                field.validators.append(validateImageSize)
            elif isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
            elif isinstance(field, forms.DateField):
                field.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
