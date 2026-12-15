import os
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.files import File
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from content.blobStorage import BlobStorage
from content.management.commands.seed import SEED_IMAGE_FOLDER
from content.models import AuditEntry, ContactMessage, Event, News, Program, RequestAttempt, SiteSettings, Testimonial
from content.staffViews import CONTENT_MODELS, MAXIMUM_FAILED_LOGINS
from content.views import MAXIMUM_MESSAGES

temporaryMediaFolder = tempfile.mkdtemp()


def tearDownModule():
    shutil.rmtree(temporaryMediaFolder, ignore_errors=True)


@override_settings(MEDIA_ROOT=temporaryMediaFolder, DEBUG=True)
class SeededTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        cls.adminUser = User.objects.get(username="admin")
        cls.editorUser = User.objects.get(username="editor")
        cls.draftNews = News.objects.filter(status="draft").first()
        cls.publishedNews = News.objects.published().first()


class SeedTests(SeededTestCase):
    def testSeedDoesNotRestoreDeletedContent(self):
        Testimonial.objects.all().delete()
        call_command("seed", verbosity=0)
        self.assertFalse(Testimonial.objects.exists())

    def testSeedTwiceAddsNoDuplicates(self):
        contentModels = [Program, News, Event, Testimonial, SiteSettings, ContactMessage, User]
        countsBefore = [model.objects.count() for model in contentModels]
        call_command("seed", verbosity=0)
        self.assertEqual(countsBefore, [model.objects.count() for model in contentModels])


    def testDeletedAccountStaysDeleted(self):
        self.editorUser.delete()
        call_command("seed", verbosity=0)
        self.assertFalse(User.objects.filter(username="editor").exists())


class HostedSeedTests(TestCase):
    def testHostedSiteNeedsItsOwnPasswords(self):
        with patch.dict("os.environ"), self.assertRaises(CommandError):
            os.environ.pop("ADMIN_PASSWORD", None)
            call_command("seed", verbosity=0)
        self.assertFalse(User.objects.exists())


class LandingPageTests(SeededTestCase):
    def testDraftsStayHidden(self):
        response = self.client.get(reverse("landingPage"))
        self.assertContains(response, self.publishedNews.newsTitle)
        for contentModel in (Program, News, Event):
            for draft in contentModel.objects.filter(status="draft"):
                self.assertNotContains(response, str(draft))


    def testNewsPagesHideDrafts(self):
        self.assertNotContains(self.client.get(reverse("newsList")), self.draftNews.newsTitle)
        self.assertEqual(self.client.get(reverse("newsDetail", args=[self.draftNews.pk])).status_code, 404)
        self.assertContains(
            self.client.get(reverse("newsDetail", args=[self.publishedNews.pk])), self.publishedNews.newsTitle
        )

    def testPastEventsAreHidden(self):
        pastEvent = Event.objects.published().first()
        pastEvent.startsAt = timezone.now() - timedelta(days=1)
        pastEvent.save()
        self.assertNotContains(self.client.get(reverse("landingPage")), pastEvent.eventTitle)


    def testNewsWithFutureDateIsHidden(self):
        self.publishedNews.publishDate = timezone.localdate() + timedelta(days=1)
        self.publishedNews.save()
        self.assertNotContains(self.client.get(reverse("landingPage")), self.publishedNews.newsTitle)
        response = self.client.get(reverse("newsDetail", args=[self.publishedNews.pk]))
        self.assertEqual(response.status_code, 404)

    def testEventStaysVisibleOnItsDay(self):
        todayEvent = Event.objects.published().first()
        todayEvent.startsAt = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        todayEvent.save()
        self.assertContains(self.client.get(reverse("landingPage")), todayEvent.eventTitle)


class ContactFormTests(TestCase):
    formData = {
        "senderFirstName": "Ana",
        "senderLastName": "Reyes",
        "senderEmail": "ana@mail.example",
        "messageText": "When does enrollment start?",
    }

    def testMessageIsSaved(self):
        response = self.client.post(reverse("landingPage"), self.formData, follow=True)
        self.assertContains(response, "Your message was sent")
        contactMessage = ContactMessage.objects.get()
        self.assertEqual(contactMessage.senderEmail, "ana@mail.example")
        self.assertFalse(contactMessage.isRead)

    def testWrongEmailIsNotSaved(self):
        response = self.client.post(reverse("landingPage"), self.formData | {"senderEmail": "ana"})
        self.assertContains(response, "Your message was not sent")
        self.assertContains(response, "When does enrollment start?")
        self.assertFalse(ContactMessage.objects.exists())


    def testHiddenFieldStopsSpam(self):
        response = self.client.post(reverse("landingPage"), self.formData | {"confirmTopic": "Offer"}, follow=True)
        self.assertContains(response, "Your message was sent")
        self.assertFalse(ContactMessage.objects.exists())

    def testRepeatedMessagesAreLimited(self):
        for _ in range(MAXIMUM_MESSAGES):
            self.client.post(reverse("landingPage"), self.formData)
        response = self.client.post(reverse("landingPage"), self.formData)
        self.assertContains(response, "Try again in 15 minutes")
        self.assertContains(response, "When does enrollment start?")
        self.assertEqual(ContactMessage.objects.count(), MAXIMUM_MESSAGES)
        self.client.post(reverse("landingPage"), self.formData, REMOTE_ADDR="10.0.0.9")
        self.assertEqual(ContactMessage.objects.count(), MAXIMUM_MESSAGES + 1)


class LoginLimitTests(TestCase):
    def setUp(self):
        User.objects.create_user("teacher", password="correctPassword1")

    def logIn(self, password):
        return self.client.post(reverse("staffLogin"), {"username": "teacher", "password": password})

    def testRepeatedFailuresAreBlocked(self):
        for _ in range(MAXIMUM_FAILED_LOGINS):
            self.assertEqual(self.logIn("wrong").status_code, 200)
        response = self.logIn("correctPassword1")
        self.assertContains(response, "Too many failed attempts", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

        RequestAttempt.objects.update(attemptedAt=timezone.now() - timedelta(minutes=16))
        self.assertEqual(self.logIn("correctPassword1").status_code, 302)

    def testSuccessfulLoginsAreNotCounted(self):
        for _ in range(MAXIMUM_FAILED_LOGINS + 2):
            self.assertEqual(self.logIn("correctPassword1").status_code, 302)


class SecurityTests(SeededTestCase):
    def testFailedLoginsAreLogged(self):
        with self.assertLogs("content.staffViews", "WARNING") as capturedLogs:
            self.client.post(reverse("staffLogin"), {"username": "admin\nfake", "password": "wrongPassword"})
        self.assertEqual(len(capturedLogs.records), 1)
        logMessage = capturedLogs.records[0].getMessage()
        self.assertIn("admin\\nfake", logMessage)
        self.assertIn("127.0.0.1", logMessage)
        self.assertNotIn("wrongPassword", logMessage)

    def testBlockedLoginsAreLogged(self):
        with self.assertLogs("content.staffViews", "WARNING") as capturedLogs:
            for _ in range(MAXIMUM_FAILED_LOGINS + 1):
                self.client.post(reverse("staffLogin"), {"username": "admin", "password": "wrongPassword"})
        self.assertIn("blocked", capturedLogs.records[-1].getMessage())

    def testStaffSessionLastsEightHours(self):
        loginData = {"username": "admin", "password": "upDavaoAdmin1"}
        response = self.client.post(reverse("staffLogin"), loginData)
        self.assertEqual(response.cookies["sessionid"]["max-age"], 8 * 60 * 60)

    def testPagesSendContentSecurityPolicy(self):
        for address in [reverse("landingPage"), reverse("staffLogin"), "/missing/"]:
            securityPolicy = self.client.get(address).headers.get("Content-Security-Policy", "")
            self.assertIn("default-src 'self'", securityPolicy)


class EmptySiteTests(TestCase):
    def testPageOpensWithoutContent(self):
        self.assertEqual(self.client.get(reverse("landingPage")).status_code, 200)


class StaffAccessTests(SeededTestCase):
    def testVisitorsAreSentToLogin(self):
        staffUrls = [
            reverse("staffDashboard"),
            reverse("editSiteSettings"),
            reverse("messageList"),
            reverse("messageDetail", args=[1]),
            reverse("auditLog"),
            reverse("changePassword"),
            reverse("accountList"),
            reverse("addAccount"),
            reverse("editAccount", args=[self.editorUser.pk]),
            reverse("contentList", args=["news"]),
            reverse("addContent", args=["news"]),
            reverse("editContent", args=["news", self.draftNews.pk]),
            reverse("deleteContent", args=["news", self.draftNews.pk]),
            reverse("deletedList", args=["news"]),
            reverse("removeContent", args=["news", self.draftNews.pk]),
        ]
        for staffUrl in staffUrls:
            with self.subTest(staffUrl=staffUrl):
                self.assertRedirects(self.client.get(staffUrl), f"{reverse('staffLogin')}?next={staffUrl}")

    def testLoggedInStaffSkipTheLoginPage(self):
        self.assertContains(self.client.get(reverse("landingPage")), "Sign In")
        self.client.force_login(self.editorUser)
        self.assertRedirects(self.client.get(reverse("staffLogin")), reverse("staffDashboard"))
        response = self.client.get(reverse("landingPage"))
        self.assertContains(response, "Open the CMS")
        self.assertNotContains(response, "Sign In")

    def testPublicPagesShowWhoIsLoggedIn(self):
        publicUrls = [
            reverse("landingPage"), reverse("newsList"), reverse("newsDetail", args=[self.publishedNews.pk])
        ]
        for publicUrl in publicUrls:
            self.assertNotContains(self.client.get(publicUrl), "Signed in as")
        for user in (self.adminUser, self.editorUser):
            self.client.force_login(user)
            for publicUrl in publicUrls:
                with self.subTest(user=user, publicUrl=publicUrl):
                    self.assertContains(self.client.get(publicUrl), f"Signed in as {user.username}")

    def testLoginPageLinksBackToTheSite(self):
        self.assertContains(self.client.get(reverse("staffLogin")), f'href="{reverse("landingPage")}">Home')

    def testAccountWithoutRoleIsRefused(self):
        self.client.force_login(User.objects.create_user("visitor"))
        for staffUrl in (reverse("staffDashboard"), reverse("contentList", args=["news"])):
            self.assertEqual(self.client.get(staffUrl).status_code, 403)

    def testUnknownContentTypeIsNotFound(self):
        self.client.force_login(self.adminUser)
        self.assertEqual(self.client.get(reverse("contentList", args=["users"])).status_code, 404)


class PreviewTests(SeededTestCase):
    def getPreview(self, contentSlug, contentItem):
        return self.client.get(reverse("previewContent", args=[contentSlug, contentItem.pk]))

    def testStaffSeeDraftsOfEachType(self):
        self.client.force_login(self.editorUser)
        Event.objects.update(startsAt=timezone.now() - timedelta(days=2))
        for contentModel in CONTENT_MODELS.values():
            contentModel.objects.update(status="draft")
        for contentSlug, contentModel in CONTENT_MODELS.items():
            with self.subTest(contentSlug=contentSlug):
                draft = contentModel.objects.first()
                self.assertNotContains(self.client.get(reverse("landingPage")), str(draft))
                response = self.getPreview(contentSlug, draft)
                self.assertContains(response, str(draft))
                self.assertContains(response, reverse("editContent", args=[contentSlug, draft.pk]))
                draft.refresh_from_db()
                self.assertEqual(draft.status, "draft")

    def testOtherDraftsStayHidden(self):
        self.client.force_login(self.adminUser)
        Program.objects.update(status="draft")
        previewedProgram = Program.objects.first()
        response = self.getPreview("programs", previewedProgram)
        self.assertEqual(list(response.context["programs"]), [previewedProgram])

    def testVisitorsAndAccountsWithoutRoleAreRefused(self):
        previewUrl = reverse("previewContent", args=["news", self.draftNews.pk])
        self.assertRedirects(self.client.get(previewUrl), f"{reverse('staffLogin')}?next={previewUrl}")
        self.client.force_login(User.objects.create_user("visitor"))
        self.assertEqual(self.client.get(previewUrl).status_code, 403)

    def testPreviewCannotSave(self):
        self.client.force_login(self.adminUser)
        previewUrl = reverse("previewContent", args=["news", self.draftNews.pk])
        self.assertEqual(self.client.post(previewUrl, {"newsTitle": "Changed"}).status_code, 405)


class AuditTests(SeededTestCase):
    def getLastEntry(self):
        entry = AuditEntry.objects.first()
        return (entry.username, entry.action, entry.itemType, entry.itemName)

    def testContentChangesAreRecorded(self):
        self.client.force_login(self.adminUser)
        formData = {"newsTitle": "Story", "newsBody": "Text", "publishDate": "2026-12-14"}
        self.client.post(reverse("addContent", args=["news"]), formData | {"status": "draft"})
        self.assertEqual(self.getLastEntry(), ("admin", "Added", "news", "Story"))
        newsId = News.objects.get(newsTitle="Story").pk
        editUrl = reverse("editContent", args=["news", newsId])
        for status, action in (
            ("draft", "Edited"),
            ("published", "Edited and published"),
            ("draft", "Edited and unpublished"),
        ):
            self.client.post(editUrl, formData | {"status": status})
            self.assertEqual(self.getLastEntry(), ("admin", action, "news", "Story"))
        self.client.post(reverse("deleteContent", args=["news", newsId]))
        self.assertEqual(self.getLastEntry(), ("admin", "Deleted", "news", "Story"))
        self.assertEqual(AuditEntry.objects.count(), 5)

    def testRejectedChangesAreNotRecorded(self):
        self.client.force_login(self.editorUser)
        self.client.post(reverse("addContent", args=["news"]), {"newsTitle": ""})
        self.client.post(reverse("deleteContent", args=["news", self.draftNews.pk]))
        self.assertFalse(AuditEntry.objects.exists())

    def testSettingsAndDeletedMessagesAreRecorded(self):
        self.client.force_login(self.adminUser)
        settingsFields = [field.name for field in SiteSettings._meta.fields if field.name != "id"]
        savedSettings = SiteSettings.objects.values(*settingsFields).get()
        self.client.post(reverse("editSiteSettings"), savedSettings | {"heroImage": "", "aboutImage": ""})
        self.assertEqual(self.getLastEntry(), ("admin", "Edited", "site settings", "UP Davao"))
        contactMessage = ContactMessage.objects.first()
        messageId, senderName = contactMessage.pk, str(contactMessage)
        self.client.post(reverse("deleteMessage", args=[messageId]))
        self.assertEqual(self.getLastEntry(), ("admin", "Deleted", "message", f"Message {messageId}"))
        self.assertNotContains(self.client.get(reverse("auditLog")), senderName)

    def testEntriesSurviveTheAccount(self):
        self.client.force_login(self.editorUser)
        self.client.post(
            reverse("addContent", args=["news"]),
            {"newsTitle": "Editor story", "newsBody": "Text", "publishDate": "2026-12-14"},
        )
        self.editorUser.delete()
        self.client.force_login(self.adminUser)
        response = self.client.get(reverse("auditLog"))
        self.assertContains(response, "Editor story")
        self.assertContains(response, "editor")


class PasswordChangeTests(SeededTestCase):
    newPassword = "jeepneyStop42"

    def changePassword(self, oldPassword, newPassword):
        return self.client.post(
            reverse("changePassword"),
            {"old_password": oldPassword, "new_password1": newPassword, "new_password2": newPassword},
        )

    def testPasswordChangeEndsOtherSessions(self):
        otherBrowser = self.client_class()
        for browser in (self.client, otherBrowser):
            browser.force_login(self.editorUser)
        response = self.changePassword("upDavaoEditor1", self.newPassword)
        self.assertRedirects(response, reverse("staffDashboard"))
        self.assertEqual(otherBrowser.get(reverse("staffDashboard")).status_code, 302)
        self.assertFalse(self.client_class().login(username="editor", password="upDavaoEditor1"))
        self.assertTrue(self.client_class().login(username="editor", password=self.newPassword))
        entry = AuditEntry.objects.get()
        self.assertEqual((entry.username, entry.action, entry.itemType), ("editor", "Changed password", "account"))

    @override_settings(IS_HOSTED=True)
    def testLiveDemoPageIsReadOnly(self):
        self.client.force_login(self.editorUser)
        response = self.client.get(reverse("changePassword"))
        self.assertContains(response, "read-only for demo purposes")
        self.assertNotContains(response, '<button class="mainButton"')
        self.assertEqual(self.changePassword("upDavaoEditor1", self.newPassword).status_code, 405)
        self.assertTrue(self.client_class().login(username="editor", password="upDavaoEditor1"))

    def testOldPasswordGuessesAreLimited(self):
        self.client.force_login(self.editorUser)
        for _ in range(MAXIMUM_FAILED_LOGINS):
            self.assertEqual(self.changePassword("wrong", self.newPassword).status_code, 200)
        response = self.changePassword("upDavaoEditor1", self.newPassword)
        self.assertContains(response, "Too many failed attempts", status_code=429)
        self.assertTrue(self.client_class().login(username="editor", password="upDavaoEditor1"))

    def testWrongOldOrWeakNewPasswordIsRejected(self):
        self.client.force_login(self.editorUser)
        for oldPassword, newPassword in (("wrong", self.newPassword), ("upDavaoEditor1", "12345")):
            with self.subTest(newPassword=newPassword):
                self.assertContains(self.changePassword(oldPassword, newPassword), "Nothing was saved")
        self.assertTrue(self.client_class().login(username="editor", password="upDavaoEditor1"))
        self.assertFalse(AuditEntry.objects.exists())


class StaffAccountTests(SeededTestCase):
    newPassword = "jeepneyStop42"

    def setUp(self):
        self.client.force_login(self.adminUser)
        self.adminRole = Group.objects.get(name="Admin")
        self.editorRole = Group.objects.get(name="Editor")
        self.editorUrl = reverse("editAccount", args=[self.editorUser.pk])

    def getActions(self):
        return [(entry.username, entry.action, entry.itemName) for entry in AuditEntry.objects.order_by("id")]

    def testAdminAddsAnAccount(self):
        formData = {"username": "maria", "role": self.editorRole.pk, "password": self.newPassword, "is_active": "on"}
        self.assertRedirects(self.client.post(reverse("addAccount"), formData), reverse("accountList"))
        browser = self.client_class()
        self.assertTrue(browser.login(username="maria", password=self.newPassword))
        self.assertEqual(browser.get(reverse("staffDashboard")).status_code, 200)
        self.assertEqual(browser.get(reverse("accountList")).status_code, 403)
        self.assertEqual(self.getActions(), [("admin", "Added as Editor", "maria")])

    def testWrongNewAccountsAreRejected(self):
        formData = {"username": "maria", "role": self.editorRole.pk, "password": self.newPassword, "is_active": "on"}
        for change in ({"password": ""}, {"password": "12345"}, {"username": "EDITOR"}, {"username": "\u0430dmin"}, {"role": ""}):
            with self.subTest(change=change):
                self.assertContains(self.client.post(reverse("addAccount"), formData | change), "Nothing was saved")
        self.assertEqual(User.objects.count(), 2)
        self.assertFalse(AuditEntry.objects.exists())

    def testDeactivatedStaffAreLoggedOut(self):
        browser = self.client_class()
        browser.force_login(self.editorUser)
        self.client.post(self.editorUrl, {"role": self.editorRole.pk})
        self.assertEqual(browser.get(reverse("staffDashboard")).status_code, 302)
        self.assertFalse(browser.login(username="editor", password="upDavaoEditor1"))
        self.assertEqual(self.getActions(), [("admin", "Deactivated", "editor")])

    def testRoleAndPasswordCanBeChanged(self):
        formData = {"username": "renamed", "role": self.adminRole.pk, "password": self.newPassword, "is_active": "on"}
        self.client.post(self.editorUrl, formData)
        self.assertTrue(self.client_class().login(username="editor", password=self.newPassword))
        self.assertEqual(list(self.editorUser.groups.all()), [self.adminRole])
        self.assertEqual(
            self.getActions(), [("admin", "Made Admin", "editor"), ("admin", "Reset password", "editor")]
        )

    def testSavingWithoutChangesKeepsThePassword(self):
        self.client.post(self.editorUrl, {"role": self.editorRole.pk, "password": "", "is_active": "on"})
        self.assertTrue(self.client_class().login(username="editor", password="upDavaoEditor1"))
        self.assertFalse(AuditEntry.objects.exists())

    def testPasswordResetKeepsOtherRolesAndOldUsernames(self):
        User.objects.create_user("EDITOR")
        self.editorUser.groups.set([self.adminRole, self.editorRole])
        shownRole = self.editorUser.groups.first()
        self.client.post(self.editorUrl, {"role": shownRole.pk, "password": self.newPassword, "is_active": "on"})
        self.assertTrue(self.client_class().login(username="editor", password=self.newPassword))
        self.assertEqual(self.editorUser.groups.count(), 2)

    def testEditPageStillShowsWhoIsLoggedIn(self):
        self.assertContains(self.client.get(self.editorUrl), "<span>admin</span>")

    @override_settings(IS_HOSTED=True)
    def testLiveDemoAccountsAreReadOnly(self):
        response = self.client.get(reverse("accountList"))
        self.assertContains(response, "read-only for demo purposes")
        self.assertContains(response, "editor")
        formData = {"username": "maria", "role": self.adminRole.pk, "password": self.newPassword, "is_active": "on"}
        for accountUrl in (reverse("addAccount"), self.editorUrl):
            with self.subTest(accountUrl=accountUrl):
                self.assertNotContains(response, accountUrl)
                self.assertEqual(self.client.get(accountUrl).status_code, 403)
                self.assertEqual(self.client.post(accountUrl, formData).status_code, 403)
        self.assertEqual(User.objects.count(), 2)
        self.assertTrue(self.client_class().login(username="editor", password="upDavaoEditor1"))

    def testAdminsCannotEditThemselvesOrSuperusers(self):
        superuser = User.objects.create_superuser("owner", password=self.newPassword)
        for account in (self.adminUser, superuser):
            with self.subTest(account=account):
                accountUrl = reverse("editAccount", args=[account.pk])
                response = self.client.post(accountUrl, {"role": self.editorRole.pk})
                self.assertEqual(response.status_code, 404)
                self.assertNotContains(self.client.get(reverse("accountList")), accountUrl)

    def testEditorsAreRefused(self):
        self.client.force_login(self.editorUser)
        formData = {"username": "maria", "role": self.adminRole.pk, "password": self.newPassword, "is_active": "on"}
        for accountUrl in (reverse("addAccount"), reverse("editAccount", args=[self.adminUser.pk]), self.editorUrl):
            self.assertEqual(self.client.post(accountUrl, formData).status_code, 403)
        self.assertEqual(User.objects.count(), 2)


class UndoDeleteTests(SeededTestCase):
    def setUp(self):
        self.client.force_login(self.adminUser)

    def getUrl(self, urlName, contentSlug, contentItem):
        return reverse(urlName, args=[contentSlug, contentItem.pk])

    def testDeletedItemsOfEachTypeCanBeRestored(self):
        Testimonial.objects.exclude(pk=Testimonial.objects.first().pk).delete()
        for contentSlug, contentModel in CONTENT_MODELS.items():
            with self.subTest(contentSlug=contentSlug):
                contentItem = contentModel.objects.published().first()
                itemName = str(contentItem)
                listUrl, deletedUrl = (reverse(name, args=[contentSlug]) for name in ("contentList", "deletedList"))
                self.client.post(self.getUrl("deleteContent", contentSlug, contentItem))
                self.client.get(listUrl)  # shows and clears the notice, which names the item
                self.assertNotContains(self.client.get(listUrl), itemName)
                self.assertNotIn(contentItem, contentModel.objects.published())
                self.assertContains(self.client.get(deletedUrl), itemName)

                self.client.post(self.getUrl("restoreContent", contentSlug, contentItem))
                contentItem.refresh_from_db()
                self.assertEqual(contentItem.status, "draft")
                self.assertContains(self.client.get(listUrl), itemName)
                self.assertNotContains(self.client.get(deletedUrl), itemName)

    def testDeletedItemCannotBeOpened(self):
        self.client.post(self.getUrl("deleteContent", "news", self.publishedNews))
        self.assertEqual(self.client.get(reverse("newsDetail", args=[self.publishedNews.pk])).status_code, 404)
        for urlName in ("editContent", "previewContent", "deleteContent"):
            self.assertEqual(self.client.get(self.getUrl(urlName, "news", self.publishedNews)).status_code, 404)

    def testOnlyPermanentDeleteRemovesTheImage(self):
        newsImage = self.publishedNews.newsImage
        self.client.post(self.getUrl("deleteContent", "news", self.publishedNews))
        self.assertTrue(newsImage.storage.exists(newsImage.name))
        self.client.post(self.getUrl("removeContent", "news", self.publishedNews))
        self.assertFalse(newsImage.storage.exists(newsImage.name))
        self.assertFalse(News.objects.filter(pk=self.publishedNews.pk).exists())
        self.assertEqual(
            list(AuditEntry.objects.values_list("action", flat=True)), ["Deleted permanently", "Deleted"]
        )

    def testItemsThatAreNotDeletedCannotBeRemovedOrRestored(self):
        for urlName in ("removeContent", "restoreContent"):
            response = self.client.post(self.getUrl(urlName, "news", self.publishedNews))
            self.assertEqual(response.status_code, 404)
        self.publishedNews.refresh_from_db()
        self.assertEqual(self.publishedNews.status, "published")

    def testEditorsAreRefused(self):
        self.client.post(self.getUrl("deleteContent", "news", self.draftNews))
        self.client.force_login(self.editorUser)
        self.assertEqual(self.client.get(reverse("deletedList", args=["news"])).status_code, 403)
        for urlName in ("removeContent", "restoreContent"):
            self.assertEqual(self.client.post(self.getUrl(urlName, "news", self.draftNews)).status_code, 403)
        self.draftNews.refresh_from_db()
        self.assertEqual(self.draftNews.status, "deleted")
        listedItems = self.client.get(reverse("contentList", args=["news"])).context["object_list"]
        self.assertNotIn(self.draftNews, listedItems)


class EditorTests(SeededTestCase):
    def setUp(self):
        self.client.force_login(self.editorUser)

    def testSentStatusIsIgnored(self):
        self.client.post(
            reverse("addContent", args=["news"]),
            {"newsTitle": "Editor story", "newsBody": "Text", "publishDate": "2026-12-14", "status": "published"},
        )
        self.assertEqual(News.objects.get(newsTitle="Editor story").status, "draft")

    def testEditorCannotChangePublishedItem(self):
        response = self.client.get(reverse("editContent", args=["news", self.publishedNews.pk]))
        self.assertEqual(response.status_code, 404)

    def testEditorCannotDeleteOrOpenAdminPages(self):
        response = self.client.post(reverse("deleteContent", args=["news", self.draftNews.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(News.objects.filter(pk=self.draftNews.pk).exists())
        for urlName in ("messageList", "editSiteSettings", "auditLog"):
            self.assertEqual(self.client.get(reverse(urlName)).status_code, 403)


class AdminTests(SeededTestCase):
    def setUp(self):
        self.client.force_login(self.adminUser)

    def testEachTypeCanBeAddedEditedPublishedAndDeleted(self):
        contentForms = {
            "programs": (
                Program,
                {"programName": "BS Test", "programLevel": "graduate", "programSummary": "Text", "displayOrder": 9},
            ),
            "news": (News, {"newsTitle": "Test story", "newsBody": "Text", "publishDate": "2026-12-14"}),
            "events": (Event, {"eventTitle": "Test event", "eventLocation": "Atrium", "startsAt": "2099-01-20T09:30"}),
            "testimonials": (
                Testimonial,
                {"studentFirstName": "Ana", "studentLastName": "Reyes", "studentCourse": "BS Test", "quoteText": "Text"},
            ),
        }
        landingUrl = reverse("landingPage")
        for contentSlug, (contentModel, formData) in contentForms.items():
            with self.subTest(contentSlug=contentSlug):
                self.client.post(reverse("addContent", args=[contentSlug]), formData | {"status": "draft"})
                contentItem = contentModel.objects.latest("pk")
                itemName = str(contentItem)
                self.assertNotContains(self.client.get(landingUrl), itemName)

                editUrl = reverse("editContent", args=[contentSlug, contentItem.pk])
                self.assertEqual(self.client.get(editUrl).status_code, 200)
                self.client.post(editUrl, formData | {"status": "published"})
                self.assertContains(self.client.get(landingUrl), itemName)

                self.client.post(reverse("deleteContent", args=[contentSlug, contentItem.pk]))
                self.assertNotContains(self.client.get(landingUrl), itemName)

    def testFileThatIsNotAnImageIsRejected(self):
        response = self.client.post(
            reverse("addContent", args=["news"]),
            {
                "newsTitle": "Bad upload",
                "newsBody": "Text",
                "publishDate": "2026-12-14",
                "status": "draft",
                "newsImage": SimpleUploadedFile("photo.jpg", b"not an image", "image/jpeg"),
            },
        )
        self.assertIn("newsImage", response.context["form"].errors)
        self.assertFalse(News.objects.filter(newsTitle="Bad upload").exists())

    def testOtherImageTypesAndLargeImagesAreRejected(self):
        for imageFormat, extraBytes in (("GIF", 0), ("PNG", 3 * 1024 * 1024)):
            imageFile = BytesIO()
            Image.new("RGB", (4, 4)).save(imageFile, imageFormat)
            imageContent = imageFile.getvalue() + b"0" * extraBytes
            with self.subTest(imageFormat=imageFormat):
                response = self.client.post(
                    reverse("addContent", args=["news"]),
                    {"newsImage": SimpleUploadedFile(f"photo.{imageFormat.lower()}", imageContent)},
                )
                self.assertIn("newsImage", response.context["form"].errors)

    def testReplacedImageIsDeleted(self):
        program = Program.objects.exclude(programImage="").first()
        oldName, storage = program.programImage.name, program.programImage.storage
        program.save()
        self.assertTrue(storage.exists(oldName))
        with open(SEED_IMAGE_FOLDER / "mainLibrary.jpg", "rb") as imageFile:
            program.programImage.save("mainLibrary.jpg", File(imageFile))
        self.assertFalse(storage.exists(oldName))
        self.assertTrue(storage.exists(program.programImage.name))

    def testSiteSettingsChangeTheLandingPage(self):
        settingsUrl = reverse("editSiteSettings")
        siteSettingsForm = self.client.get(settingsUrl).context["form"]
        formData = {name: value for name, value in siteSettingsForm.initial.items() if not name.endswith("Image")}
        self.client.post(settingsUrl, formData | {"heroHeading": "A new heading"})
        self.assertContains(self.client.get(reverse("landingPage")), "A new heading")
        self.assertTrue(SiteSettings.objects.get().heroImage)

    def testMenuShowsUnreadMessagesToAdminsOnly(self):
        ContactMessage.objects.update(isRead=True)
        pageUrl = reverse("contentList", args=["news"])
        self.assertNotContains(self.client.get(pageUrl), "badge")
        self.client_class().post(
            reverse("landingPage"),
            {"senderFirstName": "Ana", "senderLastName": "Reyes", "senderEmail": "ana@example.com", "messageText": "Hi"},
        )
        self.assertContains(self.client.get(pageUrl), '<span class="badge">1 new</span>')
        messageUrl = reverse("messageDetail", args=[ContactMessage.objects.get(isRead=False).pk])
        self.client.force_login(self.editorUser)
        self.assertNotContains(self.client.get(pageUrl), "badge")
        self.client.force_login(self.adminUser)
        self.assertNotContains(self.client.get(messageUrl), "badge")

    def testOpeningAMessageMarksItRead(self):
        contactMessage = ContactMessage.objects.get()
        self.client.get(reverse("messageDetail", args=[contactMessage.pk]))
        contactMessage.refresh_from_db()
        self.assertTrue(contactMessage.isRead)
        self.client.post(reverse("deleteMessage", args=[contactMessage.pk]))
        self.assertFalse(ContactMessage.objects.exists())


class BlobStorageTests(TestCase):
    def testImageUrlUsesTheStoreName(self):
        with patch.dict("os.environ", {"BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_StoreName_secret"}):
            imageUrl = BlobStorage().url("news/photo.jpg")
        self.assertEqual(imageUrl, "https://storename.public.blob.vercel-storage.com/news/photo.jpg")

    def testSameFileNameGetsTwoDifferentNames(self):
        blobStorage = BlobStorage()
        firstName = blobStorage.get_available_name("news\\photo.jpg")
        secondName = blobStorage.get_available_name("news\\photo.jpg")
        self.assertNotEqual(firstName, secondName)
        self.assertRegex(firstName, r"^news/photo_\w+\.jpg$")
