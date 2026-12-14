from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from content.models import Event, News, Program, SiteSettings, Testimonial


class SeedTests(TestCase):
    def setUp(self):
        call_command("seed", verbosity=0)

    def testSeedTwiceAddsNoDuplicates(self):
        contentModels = [Program, News, Event, Testimonial, SiteSettings, User]
        countsBefore = [model.objects.count() for model in contentModels]
        call_command("seed", verbosity=0)
        self.assertEqual(countsBefore, [model.objects.count() for model in contentModels])

    def testOnlyAdminCanPublishAndDelete(self):
        adminUser = User.objects.get(username="admin")
        editorUser = User.objects.get(username="editor")
        for permission in ("content.publish_content", "content.delete_news", "content.change_sitesettings"):
            self.assertTrue(adminUser.has_perm(permission))
            self.assertFalse(editorUser.has_perm(permission))
        self.assertTrue(editorUser.has_perm("content.change_news"))


class LandingPageTests(TestCase):
    def testDraftsStayHidden(self):
        call_command("seed", verbosity=0)
        response = self.client.get(reverse("landingPage"))
        self.assertContains(response, "Student film night")
        for draftTitle in ("Certificate in Food Processing", "Library hours change", "Faculty planning meeting"):
            self.assertNotContains(response, draftTitle)

    def testPageOpensWithoutContent(self):
        self.assertEqual(self.client.get(reverse("landingPage")).status_code, 200)
