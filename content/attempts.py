from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import RequestAttempt

ATTEMPT_WINDOW = timedelta(minutes=15)


def getClientAddress(request):
    if settings.IS_HOSTED:
        return request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return request.META["REMOTE_ADDR"]


def startAttempt(request, attemptType, maximumAttempts):
    RequestAttempt.objects.filter(attemptedAt__lt=timezone.now() - ATTEMPT_WINDOW).delete()
    attempt = RequestAttempt.objects.create(attemptType=attemptType, clientAddress=getClientAddress(request))
    recentAttempts = RequestAttempt.objects.filter(attemptType=attemptType, clientAddress=attempt.clientAddress)
    if recentAttempts.count() > maximumAttempts:
        attempt.delete()
        return None
    return attempt
