import os
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from content.models import ContactMessage, Event, News, Program, SiteSettings, Testimonial

CONTENT_MODELS = ["program", "news", "event", "testimonial"]

SEED_IMAGE_FOLDER = Path(__file__).resolve().parents[2] / "seedImages"

SITE_SETTINGS = {
    "schoolName": "UP Davao",
    "schoolTagline": "The city campus on Quezon Boulevard",
    "heroHeading": "A university in the middle of the city",
    "heroText": "UP Davao teaches design, computing and the arts in Poblacion, a short walk from the people and places "
    "our students learn from.",
    "aboutHeading": "Davao is our classroom",
    "aboutText": "UP Davao stands in front of Felcris Centrale on Quezon Boulevard. Jeepneys from most parts of the city "
    "stop within a few minutes of the gate.\n\n"
    "That location shapes how we teach. Architecture classes measure real streets, computing teams build tools for "
    "local offices, and student films are shown to the neighborhoods that appear in them.",
    "addressComplete": "Quezon Boulevard, in front of Felcris Centrale, Poblacion District, Davao City, Davao del Sur",
    "zipCode": "8000",
    "phoneNumber": "(082) 555 0142",
    "schoolEmail": "info@updavao.example",
}

PROGRAMS = [
    ("BS Architecture", "undergraduate", "published", "atrium.jpg",
     "Five years of design studio, with site work in Poblacion and the coastal barangays."),
    ("BS Computer Science", "undergraduate", "published", "",
     "Programming, data and systems, ending in a year-long project for a local office."),
    ("BA Communication and Media Arts", "undergraduate", "published", "",
     "Writing, film and radio in English, Filipino and Bisaya."),
    ("BS Food Technology", "undergraduate", "published", "",
     "Food chemistry, safety and product development, using cacao, durian and other local crops."),
    ("Master in Urban Studies", "graduate", "published", "quezonBoulevard.jpg",
     "Evening classes on transport, housing and flood planning for people who work in the city."),
    ("Certificate in Digital Archiving", "certificate", "draft", "",
     "A six-month course for librarians, museum staff and records officers."),
]

NEWS = [
    ("Applications for next school year are open", 2, "published", "lectureSeminar.jpg",
     "The Registrar now accepts applications for all undergraduate programs. Applicants need a Grade 12 report card, "
     "a birth certificate and two ID photos.\n\nBring the documents to the Registrar's Office, Monday to Friday, "
     "8 AM to 4 PM."),
    ("Architecture students measure the sidewalks of Quezon Boulevard", 9, "published", "quezonBoulevard.jpg",
     "Third-year students spent four Saturdays recording sidewalk widths, ramps and obstructions near the campus.\n\n"
     "The finished drawings are on display in the atrium until the end of the month."),
    ("The library now opens to Poblacion residents on Saturdays", 18, "published", "mainLibrary.jpg",
     "Residents can read in the main library every Saturday from 9 AM to 3 PM. Bring one valid ID.\n\n"
     "Borrowing is still limited to students and staff."),
    ("Computer laboratory hours change in January", 0, "draft", "",
     "The laboratory plans to stay open until 8 PM on weekdays. The schedule is not final."),
]

EVENTS = [
    ("Campus visit for Grade 12 students", "Main Gate, Quezon Boulevard", 12, 9, "published"),
    ("Student film night", "Atrium", 20, 18, "published"),
    ("Architecture studio open house", "Design Building, second floor", 33, 10, "published"),
    ("Faculty planning meeting", "Conference Room", 40, 13, "draft"),
]

TESTIMONIALS = [
    ("Mika", "Dalisay", "BS Architecture, third year",
     "My first assignment was to draw the jeepney stop I use every day. I had never really looked at it.", "published"),
    ("Paolo", "Sarmiento", "BS Computer Science, fourth year",
     "Our project replaced a barangay logbook. They still call us when they want a new feature.", "published"),
    ("Trisha", "Alcantara", "BA Communication and Media Arts, second year",
     "I wrote my first script in Bisaya here. My grandmother understood every line.", "published"),
]


class Command(BaseCommand):
    help = "Adds the demo school, demo content and two demo staff accounts"

    @transaction.atomic
    def handle(self, *args, **options):
        if SiteSettings.objects.exists():
            self.stdout.write("The site already has content. Nothing was changed.")
            return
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

        demoAccounts = [
            ("admin", self.getPassword("ADMIN_PASSWORD", "upDavaoAdmin1"), adminGroup),
            ("editor", self.getPassword("EDITOR_PASSWORD", "upDavaoEditor1"), editorGroup),
        ]
        for username, password, group in demoAccounts:
            user, isNewUser = User.objects.get_or_create(username=username)
            if isNewUser:
                user.set_password(password)
                user.save()
            user.groups.add(group)

    def getPassword(self, variableName, localPassword):
        password = os.environ.get(variableName) or (localPassword if settings.DEBUG else None)
        if not password:
            raise CommandError(f"Set {variableName} before you seed a hosted site.")
        return password

    def createContent(self):
        siteSettings = SiteSettings.objects.create(**SITE_SETTINGS)
        self.attachImage(siteSettings.heroImage, "adminBuilding.jpg")
        self.attachImage(siteSettings.aboutImage, "pathwalk.jpg")

        for displayOrder, (programName, programLevel, status, imageName, programSummary) in enumerate(
            PROGRAMS, start=1
        ):
            program, isNewProgram = Program.objects.get_or_create(
                programName=programName,
                defaults={
                    "programLevel": programLevel,
                    "programSummary": programSummary,
                    "displayOrder": displayOrder,
                    "status": status,
                },
            )
            if isNewProgram and imageName:
                self.attachImage(program.programImage, imageName)

        for newsTitle, daysAgo, status, imageName, newsBody in NEWS:
            newsItem, isNewNews = News.objects.get_or_create(
                newsTitle=newsTitle,
                defaults={
                    "newsBody": newsBody,
                    "publishDate": timezone.localdate() - timedelta(days=daysAgo),
                    "status": status,
                },
            )
            if isNewNews and imageName:
                self.attachImage(newsItem.newsImage, imageName)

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
                "messageText": "Is there a dormitory for first-year students who live outside Davao City?",
            },
        )

    def attachImage(self, imageField, imageName):
        with open(SEED_IMAGE_FOLDER / imageName, "rb") as imageFile:
            imageField.save(imageName, File(imageFile))
