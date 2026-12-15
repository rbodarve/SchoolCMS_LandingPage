import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.forms import modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView, View
from django.views.generic.detail import SingleObjectMixin

from .attempts import getClientAddress, startAttempt
from .forms import StaffAccountForm, StaffForm
from .models import AuditEntry, ContactMessage, Event, News, Program, PublishableContent, SiteSettings, Testimonial
from .views import previewPage

CONTENT_MODELS = {"programs": Program, "news": News, "events": Event, "testimonials": Testimonial}

MAXIMUM_FAILED_LOGINS = 10

logger = logging.getLogger(__name__)


def recordChange(request, action, itemType, itemName):
    AuditEntry.objects.create(
        username=request.user.get_username(), action=action, itemType=itemType, itemName=itemName
    )


class StaffLoginView(LoginView):
    template_name = "staff/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        self.loginAttempt = startAttempt(request, "login", MAXIMUM_FAILED_LOGINS)
        if self.loginAttempt is None:
            logger.warning("Login blocked: address %s", getClientAddress(request))
            pageContext = self.get_context_data(form=AuthenticationForm(request), isLimited=True)
            return self.render_to_response(pageContext, status=429)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        self.loginAttempt.delete()
        return super().form_valid(form)

    def form_invalid(self, form):
        username = form.cleaned_data.get("username")
        logger.warning("Login failed: username %r, address %s", username, getClientAddress(self.request))
        return super().form_invalid(form)


class StaffPasswordView(PasswordChangeView):
    template_name = "staff/passwordForm.html"
    success_url = reverse_lazy("staffDashboard")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field in form.fields.values():
            field.disabled = settings.IS_HOSTED
        return form

    def get_context_data(self, **kwargs):
        return super().get_context_data(isReadOnly=settings.IS_HOSTED, **kwargs)

    def post(self, request, *args, **kwargs):
        # The live demo is shared, so one visitor must not lock out the others.
        if settings.IS_HOSTED:
            return self.http_method_not_allowed(request)
        self.passwordAttempt = startAttempt(request, "password", MAXIMUM_FAILED_LOGINS)
        if self.passwordAttempt is None:
            logger.warning("Password change blocked: address %s", getClientAddress(request))
            # An empty form, so the page does not reveal whether the old password was right.
            pageContext = self.get_context_data(form=self.form_class(request.user), isLimited=True)
            return self.render_to_response(pageContext, status=429)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        self.passwordAttempt.delete()
        response = super().form_valid(form)
        recordChange(self.request, "Changed password", "account", self.request.user.get_username())
        messages.success(self.request, "Changed your password.")
        return response


class ContentMixin(PermissionRequiredMixin):
    permissionAction = "view"

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.contentSlug = kwargs["contentSlug"]
        self.contentModel = CONTENT_MODELS.get(self.contentSlug)
        if self.contentModel is None:
            raise Http404
        self.canPublish = request.user.has_perm("content.publish_content")

    def get_permission_required(self):
        return [f"content.{self.permissionAction}_{self.contentModel._meta.model_name}"]

    def get_queryset(self):
        return self.contentModel.objects.exclude(status=PublishableContent.DELETED)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            contentSlug=self.contentSlug,
            contentName=self.contentModel._meta.verbose_name,
            contentNamePlural=self.contentModel._meta.verbose_name_plural,
            canPublish=self.canPublish,
            **kwargs,
        )

    def get_success_url(self):
        return reverse("contentList", args=[self.contentSlug])


class ContentFormMixin(ContentMixin):
    template_name = "staff/contentForm.html"

    def get_form_class(self):
        return modelform_factory(self.contentModel, form=StaffForm, fields="__all__")

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"canPublish": self.canPublish}

    def form_valid(self, form):
        action = "Edited" if self.object else "Added"
        response = super().form_valid(form)
        if "status" in form.changed_data:
            isPublished = self.object.status == PublishableContent.PUBLISHED
            action += " and published" if isPublished else " and unpublished"
        recordChange(self.request, action, self.contentModel._meta.verbose_name, str(self.object))
        messages.success(self.request, f"Saved “{self.object}” as {self.object.get_status_display().lower()}.")
        return response


class ContentListView(ContentMixin, ListView):
    template_name = "staff/contentList.html"
    paginate_by = 20


class ContentCreateView(ContentFormMixin, CreateView):
    permissionAction = "add"


class ContentUpdateView(ContentFormMixin, UpdateView):
    permissionAction = "change"

    def get_queryset(self):
        contentItems = super().get_queryset()
        return contentItems if self.canPublish else contentItems.filter(status=PublishableContent.DRAFT)


class ContentPreviewView(ContentUpdateView):
    http_method_names = ["get"]

    def get(self, request, *args, **kwargs):
        return previewPage(request, self.get_object(), self.contentSlug)


class ContentDeleteView(ContentMixin, DeleteView):
    permissionAction = "delete"
    template_name = "staff/contentDelete.html"

    def form_valid(self, form):
        self.object.status = PublishableContent.DELETED
        self.object.save()
        recordChange(self.request, "Deleted", self.contentModel._meta.verbose_name, str(self.object))
        messages.success(self.request, f"Deleted “{self.object}”. You can restore it from the deleted items.")
        return redirect(self.get_success_url())


class DeletedContentMixin(ContentMixin):
    permissionAction = "delete"

    def get_queryset(self):
        return self.contentModel.objects.filter(status=PublishableContent.DELETED).order_by("-updatedAt")

    def get_success_url(self):
        return reverse("deletedList", args=[self.contentSlug])


class DeletedListView(DeletedContentMixin, ListView):
    template_name = "staff/deletedList.html"
    paginate_by = 20


class ContentRestoreView(DeletedContentMixin, SingleObjectMixin, View):
    def post(self, request, *args, **kwargs):
        contentItem = self.get_object()
        contentItem.status = PublishableContent.DRAFT
        contentItem.save()
        recordChange(request, "Restored", self.contentModel._meta.verbose_name, str(contentItem))
        messages.success(request, f"Restored “{contentItem}” as a draft.")
        return redirect(self.get_success_url())


class ContentRemoveView(DeletedContentMixin, DeleteView):
    template_name = "staff/contentRemove.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        recordChange(self.request, "Deleted permanently", self.contentModel._meta.verbose_name, str(self.object))
        messages.success(self.request, f"Deleted “{self.object}” permanently.")
        return response


class AdminOnlyMixin(PermissionRequiredMixin):
    # Only Admins hold this permission. A new one would not reach sites that are already seeded.
    permission_required = "content.change_sitesettings"


class AccountListView(AdminOnlyMixin, ListView):
    queryset = User.objects.order_by("username").prefetch_related("groups")
    template_name = "staff/accountList.html"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        return super().get_context_data(isReadOnly=settings.IS_HOSTED, **kwargs)


class AccountFormMixin(AdminOnlyMixin):
    form_class = StaffAccountForm
    template_name = "staff/accountForm.html"
    success_url = reverse_lazy("accountList")
    context_object_name = "account"  # The default, "user", would replace the logged in user on the page.

    def has_permission(self):
        # The live demo is shared, so one visitor must not lock out the others.
        return not settings.IS_HOSTED and super().has_permission()

    def form_valid(self, form):
        role = form.cleaned_data["role"]
        if self.object is None:
            actions = [f"Added as {role}"]
        else:
            actions = []
            if "role" in form.changed_data:
                actions.append(f"Made {role}")
            if "is_active" in form.changed_data:
                actions.append("Reactivated" if form.cleaned_data["is_active"] else "Deactivated")
            if form.cleaned_data["password"]:
                actions.append("Reset password")
        response = super().form_valid(form)
        for action in actions:
            recordChange(self.request, action, "account", self.object.username)
        messages.success(self.request, f"Saved the account “{self.object.username}”.")
        return response


class AccountCreateView(AccountFormMixin, CreateView):
    pass


class AccountUpdateView(AccountFormMixin, UpdateView):
    def get_queryset(self):
        # Admins cannot edit themselves, so the one who makes a change always stays an Admin.
        # ponytail: two Admins who demote each other at the same instant both succeed; lock the rows if that matters.
        return User.objects.filter(is_superuser=False).exclude(pk=self.request.user.pk)


class AuditLogView(AdminOnlyMixin, ListView):
    model = AuditEntry
    template_name = "staff/auditLog.html"
    paginate_by = 20


@login_required
@permission_required("content.view_program", raise_exception=True)
def staffDashboard(request):
    contentCounts = []
    draftItems = []
    for contentSlug, contentModel in CONTENT_MODELS.items():
        drafts = contentModel.objects.filter(status=PublishableContent.DRAFT)
        contentCounts.append(
            {
                "contentSlug": contentSlug,
                "contentNamePlural": contentModel._meta.verbose_name_plural,
                "publishedCount": contentModel.objects.published().count(),
                "draftCount": len(drafts),
            }
        )
        draftItems += [
            {"contentSlug": contentSlug, "contentName": contentModel._meta.verbose_name, "contentItem": draft}
            for draft in drafts
        ]
    draftItems.sort(key=lambda draft: draft["contentItem"].updatedAt, reverse=True)
    return render(
        request,
        "staff/dashboard.html",
        {
            "contentCounts": contentCounts,
            "draftItems": draftItems,
        },
    )


@login_required
@permission_required("content.change_sitesettings", raise_exception=True)
def editSiteSettings(request):
    siteSettingsForm = modelform_factory(SiteSettings, form=StaffForm, fields="__all__")(
        request.POST or None, request.FILES or None, instance=SiteSettings.objects.first()
    )
    if siteSettingsForm.is_valid():
        siteSettings = siteSettingsForm.save()
        recordChange(request, "Edited", "site settings", str(siteSettings))
        messages.success(request, "Saved the site settings.")
        return redirect("editSiteSettings")
    return render(request, "staff/siteSettings.html", {"form": siteSettingsForm})


@login_required
@permission_required("content.view_contactmessage", raise_exception=True)
def messageList(request):
    return render(request, "staff/messageList.html", {"contactMessages": ContactMessage.objects.all()})


@login_required
@permission_required("content.view_contactmessage", raise_exception=True)
def messageDetail(request, messageId):
    contactMessage = get_object_or_404(ContactMessage, pk=messageId)
    if not contactMessage.isRead:
        contactMessage.isRead = True
        contactMessage.save()
    return render(request, "staff/messageDetail.html", {"contactMessage": contactMessage})


@require_POST
@login_required
@permission_required("content.delete_contactmessage", raise_exception=True)
def deleteMessage(request, messageId):
    get_object_or_404(ContactMessage, pk=messageId).delete()
    # The sender is left out so that deleting a message also removes their name.
    recordChange(request, "Deleted", "message", f"Message {messageId}")
    messages.success(request, "Deleted the message.")
    return redirect("messageList")
