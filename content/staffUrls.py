from django.contrib.auth.views import LogoutView
from django.urls import path

from . import staffViews

urlpatterns = [
    path("login/", staffViews.StaffLoginView.as_view(), name="staffLogin"),
    path("logout/", LogoutView.as_view(), name="staffLogout"),
    path("password/", staffViews.StaffPasswordView.as_view(), name="changePassword"),
    path("", staffViews.staffDashboard, name="staffDashboard"),
    path("settings/", staffViews.editSiteSettings, name="editSiteSettings"),
    path("accounts/", staffViews.AccountListView.as_view(), name="accountList"),
    path("accounts/add/", staffViews.AccountCreateView.as_view(), name="addAccount"),
    path("accounts/<int:pk>/edit/", staffViews.AccountUpdateView.as_view(), name="editAccount"),
    path("audit/", staffViews.AuditLogView.as_view(), name="auditLog"),
    path("messages/", staffViews.messageList, name="messageList"),
    path("messages/<int:messageId>/", staffViews.messageDetail, name="messageDetail"),
    path("messages/<int:messageId>/delete/", staffViews.deleteMessage, name="deleteMessage"),
    path("<slug:contentSlug>/", staffViews.ContentListView.as_view(), name="contentList"),
    path("<slug:contentSlug>/add/", staffViews.ContentCreateView.as_view(), name="addContent"),
    path("<slug:contentSlug>/deleted/", staffViews.DeletedListView.as_view(), name="deletedList"),
    path("<slug:contentSlug>/<int:pk>/edit/", staffViews.ContentUpdateView.as_view(), name="editContent"),
    path("<slug:contentSlug>/<int:pk>/preview/", staffViews.ContentPreviewView.as_view(), name="previewContent"),
    path("<slug:contentSlug>/<int:pk>/delete/", staffViews.ContentDeleteView.as_view(), name="deleteContent"),
    path("<slug:contentSlug>/<int:pk>/restore/", staffViews.ContentRestoreView.as_view(), name="restoreContent"),
    path("<slug:contentSlug>/<int:pk>/remove/", staffViews.ContentRemoveView.as_view(), name="removeContent"),
]
