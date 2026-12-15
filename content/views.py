from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .attempts import startAttempt
from .forms import ContactForm
from .models import Event, News, Program, SiteSettings, Testimonial

LANDING_NEWS_COUNT = 4
MAXIMUM_MESSAGES = 5


def getVisibleNews():
    return News.objects.published().filter(publishDate__lte=timezone.localdate())


def withPreview(contentItems, previewItem):
    if isinstance(previewItem, contentItems.model):
        return contentItems | contentItems.model.objects.filter(pk=previewItem.pk)
    return contentItems


def landingPage(request):
    contactForm = ContactForm(request.POST or None)
    if contactForm.is_valid():
        isSpam = bool(contactForm.cleaned_data["confirmTopic"])
        if isSpam or startAttempt(request, "contact", MAXIMUM_MESSAGES):
            if not isSpam:
                contactForm.save()
            messages.success(request, "Your message was sent. We will reply by email.", extra_tags="contact")
            return redirect(f"{reverse('landingPage')}#contact")
        contactForm.add_error(None, "You sent several messages already. Try again in 15 minutes.")
    return renderLandingPage(request, contactForm)


def renderLandingPage(request, contactForm, previewItem=None, **pageContext):
    startOfToday = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return render(
        request,
        "content/landingPage.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "programs": withPreview(Program.objects.published(), previewItem),
            "newsItems": getVisibleNews()[:LANDING_NEWS_COUNT],
            "events": withPreview(Event.objects.published().filter(startsAt__gte=startOfToday), previewItem),
            "testimonials": withPreview(Testimonial.objects.published(), previewItem),
            "contactForm": contactForm,
            "previewItem": previewItem,
            **pageContext,
        },
    )


def newsList(request):
    return render(
        request,
        "content/newsList.html",
        {"siteSettings": SiteSettings.objects.first(), "newsItems": getVisibleNews()},
    )


def newsDetail(request, newsId):
    return renderNewsDetail(request, get_object_or_404(getVisibleNews(), pk=newsId))


def renderNewsDetail(request, newsItem, **pageContext):
    return render(
        request,
        "content/newsDetail.html",
        {"siteSettings": SiteSettings.objects.first(), "newsItem": newsItem, **pageContext},
    )


def previewPage(request, previewItem, contentSlug):
    if isinstance(previewItem, News):
        return renderNewsDetail(request, previewItem, previewItem=previewItem, contentSlug=contentSlug)
    return renderLandingPage(request, ContactForm(), previewItem, contentSlug=contentSlug)
