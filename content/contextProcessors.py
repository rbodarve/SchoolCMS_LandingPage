from .models import ContactMessage


def unreadMessages(request):
    # The method itself, not its result: the query runs only on pages that show the count.
    return {"unreadCount": ContactMessage.objects.filter(isRead=False).count}
