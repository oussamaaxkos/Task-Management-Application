from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Notification, Task


def user_notification_group(user_id):
    return f"user-notifications-{user_id}"


def notify_task_status_changed(task, actor, status):
    recipient_ids = set(
        task.invitations.filter(accepted=True).values_list("invited_user_id", flat=True)
    )
    recipient_ids.add(task.owner_id)
    recipient_ids.discard(actor.id)

    channel_layer = get_channel_layer()
    message = (
        f'{actor.username} changed "{task.title}" to '
        f'{dict(Task.STATUS_CHOICES)[status]}.'
    )
    for user_id in recipient_ids:
        notification = Notification.objects.create(
            recipient_id=user_id,
            task=task,
            message=message,
        )
        async_to_sync(channel_layer.group_send)(
            user_notification_group(user_id),
            {
                "type": "task.status_changed",
                "id": notification.id,
                "message": message,
                "created_at": notification.created_at.strftime("%d %b %H:%M"),
            },
        )
