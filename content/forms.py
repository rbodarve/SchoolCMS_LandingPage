import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

from .models import ContactMessage

MAX_IMAGE_MEGABYTES = 2
IMAGE_EXTENSIONS = ["jpg", "jpeg", "png"]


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
                field.validators += [validateImageSize, FileExtensionValidator(IMAGE_EXTENSIONS)]
                field.widget.attrs["accept"] = ".jpg,.jpeg,.png"
            elif isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
            elif isinstance(field, forms.DateField):
                field.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class ContactForm(forms.ModelForm):
    confirmTopic = forms.CharField(
        required=False,
        label="Leave this field empty",
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"}),
    )

    class Meta:
        model = ContactMessage
        fields = ["senderFirstName", "senderLastName", "senderEmail", "messageText"]
        labels = {
            "senderFirstName": "First name",
            "senderLastName": "Last name",
            "senderEmail": "Email",
            "messageText": "Message",
        }
        widgets = {
            "senderFirstName": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "senderLastName": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "senderEmail": forms.EmailInput(attrs={"autocomplete": "email"}),
            "messageText": forms.Textarea(attrs={"rows": 5}),
        }
