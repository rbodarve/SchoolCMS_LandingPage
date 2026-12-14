from datetime import timedelta

from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from content.models import ContactMessage, Event, News, Program, SiteSettings, Testimonial

CONTENT_MODELS = ["program", "news", "event", "testimonial"]

SITE_SETTINGS = {
    "schoolName": "Talahib College",
    "schoolTagline": "A public college in the Pampanga lowlands",
    "heroHeading": "Learn close to the ground",
    "heroText": "Talahib College teaches farming, engineering and the arts to students from Pampanga and nearby provinces.",
    "aboutHeading": "Built on ground that had to start over",
    "aboutText": "The college opened in 1996 with two classrooms and eighty students, on land still grey with lahar. "
    "It is named after the tall grass that grew back first.\n\n"
    "Most classes still include work outside the room: in the demonstration farm, the materials laboratory, "
    "or the towns along the Pasig-Potrero River.",
    "addressComplete": "Talahib Road, Barangay San Roque, Pampanga",
    "zipCode": "2000",
    "phoneNumber": "(045) 555 0142",
    "schoolEmail": "info@talahib.example",
}

PROGRAMS = [
    ("BS Agriculture", "undergraduate", "Crop science and soil recovery, with two semesters on the college farm.", "published"),
    ("BS Civil Engineering", "undergraduate", "Structures, water and roads, with a focus on flood-prone towns.", "published"),
    ("BS Computer Science", "undergraduate", "Programming, data and systems, ending in a year-long team project.", "published"),
    ("BA Communication Arts", "undergraduate", "Writing, film and radio in English, Filipino and Kapampangan.", "published"),
    ("MS Soil Science", "graduate", "Two years of laboratory and field research on volcanic soils.", "published"),
    ("Certificate in Food Processing", "certificate", "A six-month evening course for small food producers.", "draft"),
]

NEWS = [
    ("Applications for next school year are open", 2, "published",
     "The Registrar now accepts applications for all undergraduate programs. Applicants need a Grade 12 report card, "
     "a birth certificate and two ID photos.\n\nBring the documents to the Registrar's Office, Monday to Friday, 8 AM to 4 PM."),
    ("Engineering students map drainage in three barangays", 9, "published",
     "Third-year civil engineering students spent four weekends measuring canals and culverts. "
     "They gave the finished maps to the barangay councils, which will use them to plan repairs before the rainy season."),
    ("College farm harvests its first lahar-grown peanuts", 18, "published",
     "The half-hectare plot was bare sand two years ago. Agriculture students added rice-hull compost each season "
     "and recorded how the soil changed. The harvest will be used as seed for a larger plot."),
    ("Library hours change in January", 0, "draft",
     "The library plans to stay open until 8 PM on weekdays. The schedule is not final."),
]

EVENTS = [
    ("Campus visit for Grade 12 students", "Main Gate", 12, 9, "published"),
    ("Student film night", "Amphitheater", 20, 18, "published"),
    ("Farm open day", "Demonstration Farm", 33, 7, "published"),
    ("Faculty planning meeting", "Conference Room", 40, 13, "draft"),
]

TESTIMONIALS = [
    ("Mika", "Lacsina", "BS Agriculture, third year",
     "My first assignment was to dig a hole and describe every layer. I still use that notebook.", "published"),
    ("Paolo", "Dizon", "BS Civil Engineering, fourth year",
     "We surveyed the canal behind my own house. My neighbors asked me what the numbers meant.", "published"),
    ("Trisha", "Manalang", "BA Communication Arts, second year",
     "I had never written a script in Kapampangan before. Now I do not want to stop.", "published"),
]


class Command(BaseCommand):
    help = "Adds the demo school, demo content and two demo staff accounts"

    @transaction.atomic
    def handle(self, *args, **options):
        self.createStaffAccounts()
        self.createContent()
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))

    def createStaffAccounts(self):
        contentPermissions = Permission.objects.filter(content_type__app_label="content")
        editorCodenames = [
            f"{action}_{modelName}" for action in ("view", "add", "change") for modelName in CONTENT_MODELS
        ]

        adminGroup, _ = Group.objects.get_or_create(name="Admin")
        adminGroup.permissions.set(contentPermissions)
        editorGroup, _ = Group.objects.get_or_create(name="Editor")
        editorGroup.permissions.set(contentPermissions.filter(codename__in=editorCodenames))

        demoAccounts = [("admin", "talahibAdmin1", adminGroup), ("editor", "talahibEditor1", editorGroup)]
        for username, password, group in demoAccounts:
            user, isNewUser = User.objects.get_or_create(username=username)
            if isNewUser:
                user.set_password(password)
                user.save()
            user.groups.add(group)

    def createContent(self):
        SiteSettings.objects.get_or_create(pk=1, defaults=SITE_SETTINGS)

        for displayOrder, (programName, programLevel, programSummary, status) in enumerate(PROGRAMS, start=1):
            Program.objects.get_or_create(
                programName=programName,
                defaults={
                    "programLevel": programLevel,
                    "programSummary": programSummary,
                    "displayOrder": displayOrder,
                    "status": status,
                },
            )

        for newsTitle, daysAgo, status, newsBody in NEWS:
            News.objects.get_or_create(
                newsTitle=newsTitle,
                defaults={
                    "newsBody": newsBody,
                    "publishDate": timezone.localdate() - timedelta(days=daysAgo),
                    "status": status,
                },
            )

        for eventTitle, eventLocation, daysAhead, startHour, status in EVENTS:
            startsAt = timezone.localtime() + timedelta(days=daysAhead)
            Event.objects.get_or_create(
                eventTitle=eventTitle,
                defaults={
                    "eventLocation": eventLocation,
                    "startsAt": startsAt.replace(hour=startHour, minute=0, second=0, microsecond=0),
                    "status": status,
                },
            )

        for studentFirstName, studentLastName, studentCourse, quoteText, status in TESTIMONIALS:
            Testimonial.objects.get_or_create(
                studentFirstName=studentFirstName,
                studentLastName=studentLastName,
                defaults={"studentCourse": studentCourse, "quoteText": quoteText, "status": status},
            )

        ContactMessage.objects.get_or_create(
            senderEmail="parent@mail.example",
            defaults={
                "senderFirstName": "Liza",
                "senderLastName": "Guinto",
                "messageText": "Is there a dormitory for first-year students who live outside Pampanga?",
            },
        )
