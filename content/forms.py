import re

from django import forms
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import password_validators_help_text_html, validate_password
from django.contrib.auth.validators import ASCIIUsernameValidator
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


class StaffAccountForm(forms.ModelForm):
    role = forms.ModelChoiceField(Group.objects.order_by("name"))
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=password_validators_help_text_html,
    )

    field_order = ["username", "role", "password", "is_active"]

    class Meta:
        model = User
        # Without "password": the form would copy it to the account as plain text, or empty it.
        fields = ["username", "is_active"]
        labels = {"is_active": "Can log in"}
        help_texts = {"username": "English letters, numbers and @ . + - _ only. It cannot be changed later.", "is_active": ""}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # The audit log stores usernames as text, so a name must keep meaning the same person.
            self.fields["username"].disabled = True
            self.fields["username"].help_text = ""
            self.fields["password"].required = False
            self.fields["password"].label = "New password (leave empty to keep the current one)"
            self.initial["role"] = self.instance.groups.first()

    def clean_username(self):
        username = self.cleaned_data["username"]
        if not self.instance.pk:
            # Letters from other alphabets can look the same, such as a Cyrillic "a" in "admin".
            ASCIIUsernameValidator()(username)
            if User.objects.filter(username__iexact=username).exists():
                raise ValidationError("This username is already used.")
        return username

    def clean(self):
        super().clean()
        password = self.cleaned_data.get("password")
        if password:
            try:
                validate_password(password, User(username=self.cleaned_data.get("username", "")))
            except ValidationError as error:
                self.add_error("password", error)

    def save(self, commit=True):
        account = super().save(commit=False)
        if self.cleaned_data["password"]:
            account.set_password(self.cleaned_data["password"])
        account.save()
        if "role" in self.changed_data:
            account.groups.set([self.cleaned_data["role"]])
        return account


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
