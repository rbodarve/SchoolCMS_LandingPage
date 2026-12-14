from django.shortcuts import render

from .models import Event, News, Program, SiteSettings, Testimonial


def landingPage(request):
    return render(
        request,
        "content/landingPage.html",
        {
            "siteSettings": SiteSettings.objects.first(),
            "programs": Program.objects.published(),
            "newsItems": News.objects.published(),
            "events": Event.objects.published(),
            "testimonials": Testimonial.objects.published(),
        },
    )
