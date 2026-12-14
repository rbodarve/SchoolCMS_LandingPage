from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import ContactForm
from .models import Event, News, Program, SiteSettings, Testimonial

LANDING_NEWS_COUNT = 4


def getVisibleNews():
    return News.objects.published().filter(publishDate__lte=timezone.localdate())


def landingPage(request):
    contactForm = ContactForm(request.POST or None)
    if contactForm.is_valid():
        contactForm.save()
        messages.success(request, "Your message was sent. We will reply by email.", extra_tags="contact")
        return redirect(f"{reverse('landingPage')}#contact")
    startOfToday = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return render(
        request,
        "content/landingPage.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "programs": Program.objects.published(),
            "newsItems": getVisibleNews()[:LANDING_NEWS_COUNT],
            "events": Event.objects.published().filter(startsAt__gte=startOfToday),
            "testimonials": Testimonial.objects.published(),
            "contactForm": contactForm,
        },
    )


def newsList(request):
    return render(
        request,
        "content/newsList.html",
        {"siteSettings": SiteSettings.objects.first(), "newsItems": getVisibleNews()},
    )


def newsDetail(request, newsId):
    return render(
        request,
        "content/newsDetail.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "newsItem": get_object_or_404(getVisibleNews(), pk=newsId),
        },
    )
