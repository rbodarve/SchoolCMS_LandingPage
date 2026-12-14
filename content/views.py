from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import ContactForm
from .models import Event, News, Program, SiteSettings, Testimonial

LANDING_NEWS_COUNT = 4


def landingPage(request):
    contactForm = ContactForm(request.POST or None)
    if contactForm.is_valid():
        contactForm.save()
        messages.success(request, "Your message was sent. We will reply by email.", extra_tags="contact")
        return redirect(f"{reverse('landingPage')}#contact")
    return render(
        request,
        "content/landingPage.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "programs": Program.objects.published(),
            "newsItems": News.objects.published()[:LANDING_NEWS_COUNT],
            "events": Event.objects.published().filter(startsAt__gte=timezone.now()),
            "testimonials": Testimonial.objects.published(),
            "contactForm": contactForm,
        },
    )


def newsList(request):
    return render(
        request,
        "content/newsList.html",
        {"siteSettings": SiteSettings.objects.first(), "newsItems": News.objects.published()},
    )


def newsDetail(request, newsId):
    return render(
        request,
        "content/newsDetail.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "newsItem": get_object_or_404(News.objects.published(), pk=newsId),
        },
    )
