from .models import ContactMessage


def unreadMessages(request):
    return {"unreadCount": ContactMessage.objects.filter(isRead=False).count}
