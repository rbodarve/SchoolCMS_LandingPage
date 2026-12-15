from django.db import models
from django.utils import timezone


class PublishedQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=PublishableContent.PUBLISHED)


class ImageOwner(models.Model):
    class Meta:
        abstract = True

    def getImages(self):
        imageFields = [field for field in self._meta.fields if isinstance(field, models.ImageField)]
        return {image.name: image.storage for image in (getattr(self, field.name) for field in imageFields) if image}

    def save(self, *args, **kwargs):
        savedItem = type(self).objects.filter(pk=self.pk).first()
        oldImages = savedItem.getImages() if savedItem else {}
        super().save(*args, **kwargs)
        currentImages = self.getImages()
        for imageName, storage in oldImages.items():
            if imageName not in currentImages:
                storage.delete(imageName)

    def delete(self, *args, **kwargs):
        oldImages = self.getImages()
        deletedCounts = super().delete(*args, **kwargs)
        for imageName, storage in oldImages.items():
            storage.delete(imageName)
        return deletedCounts


class PublishableContent(ImageOwner):
    DRAFT = "draft"
    PUBLISHED = "published"
    STATUS_CHOICES = [(DRAFT, "Draft"), (PUBLISHED, "Published")]
    DELETED = "deleted"  # Not a choice, so that a form cannot set it.

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT)
    updatedAt = models.DateTimeField(auto_now=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        abstract = True


class Program(PublishableContent):
    LEVEL_CHOICES = [
        ("undergraduate", "Undergraduate"),
        ("graduate", "Graduate"),
        ("certificate", "Certificate"),
    ]

    programName = models.CharField(max_length=150)
    programLevel = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    programSummary = models.TextField(max_length=400)
    programImage = models.ImageField(upload_to="programs/", blank=True)
    displayOrder = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["displayOrder", "programName"]

    def __str__(self):
        return self.programName


class News(PublishableContent):
    newsTitle = models.CharField(max_length=200)
    newsBody = models.TextField()
    newsImage = models.ImageField(upload_to="news/", blank=True)
    publishDate = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-publishDate", "-id"]
        verbose_name_plural = "news"

    def __str__(self):
        return self.newsTitle


class Event(PublishableContent):
    eventTitle = models.CharField(max_length=200)
    eventLocation = models.CharField(max_length=200)
    startsAt = models.DateTimeField()

    class Meta:
        ordering = ["startsAt"]

    def __str__(self):
        return self.eventTitle


class Testimonial(PublishableContent):
    studentFirstName = models.CharField(max_length=80)
    studentLastName = models.CharField(max_length=80)
    studentCourse = models.CharField(max_length=150)
    quoteText = models.TextField(max_length=400)
    studentPhoto = models.ImageField(upload_to="testimonials/", blank=True)

    class Meta:
        ordering = ["studentLastName", "studentFirstName"]

    def __str__(self):
        return f"{self.studentFirstName} {self.studentLastName}"


class ContactMessage(models.Model):
    senderFirstName = models.CharField(max_length=80)
    senderLastName = models.CharField(max_length=80)
    senderEmail = models.EmailField()
    messageText = models.TextField(max_length=2000)
    receivedAt = models.DateTimeField(auto_now_add=True)
    isRead = models.BooleanField(default=False)

    class Meta:
        ordering = ["-receivedAt"]

    def __str__(self):
        return f"{self.senderFirstName} {self.senderLastName}"


class RequestAttempt(models.Model):
    attemptType = models.CharField(max_length=20)
    clientAddress = models.CharField(max_length=45)
    attemptedAt = models.DateTimeField(auto_now_add=True, db_index=True)


class AuditEntry(models.Model):
    # Names are copied as text so an entry outlives the account and the item.
    username = models.CharField(max_length=150)
    action = models.CharField(max_length=30)
    itemType = models.CharField(max_length=30)
    itemName = models.CharField(max_length=200)
    recordedAt = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        default_permissions = []


class SiteSettings(ImageOwner):
    schoolName = models.CharField(max_length=150)
    schoolTagline = models.CharField(max_length=200)
    heroHeading = models.CharField(max_length=150)
    heroText = models.TextField(max_length=400)
    heroImage = models.ImageField(upload_to="site/", blank=True)
    aboutHeading = models.CharField(max_length=150)
    aboutText = models.TextField()
    aboutImage = models.ImageField(upload_to="site/", blank=True)
    addressComplete = models.CharField(max_length=250)
    zipCode = models.CharField(max_length=10)
    phoneNumber = models.CharField(max_length=40)
    schoolEmail = models.EmailField()

    class Meta:
        verbose_name_plural = "site settings"
        permissions = [("publish_content", "Can publish content")]

    def __str__(self):
        return self.schoolName

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
