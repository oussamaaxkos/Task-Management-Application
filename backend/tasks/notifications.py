import logging
import smtplib

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from redis.exceptions import RedisError

from .models import Notification, Task


logger = logging.getLogger(__name__)


def user_notification_group(user_id):
    return f"user-notifications-{user_id}"


def notify_task_status_changed(task, actor, status):
    recipient_ids = set(
        task.invitations.filter(accepted=True).values_list("invited_user_id", flat=True)
    )
    recipient_ids.add(task.owner_id)
    recipient_ids.discard(actor.id)

    recipients = get_user_model().objects.filter(pk__in=recipient_ids)
    channel_layer = get_channel_layer()
    status_label = dict(Task.STATUS_CHOICES)[status]
    message = (
        f'{actor.username} changed "{task.title}" to '
        f"{status_label}."
    )
    subject = f'TaskFlow: "{task.title}" status changed'
    for recipient in recipients:
        notification = Notification.objects.create(
            recipient=recipient,
            task=task,
            message=message,
        )
        if recipient.email:
            email_body = (
                f"Hello {recipient.username},\n\n"
                f"{actor.username} changed the status of \"{task.title}\" to "
                f"{status_label}.\n"
            )
            try:
                send_mail(
                    subject,
                    email_body,
                    settings.DEFAULT_FROM_EMAIL,
                    [recipient.email],
                    fail_silently=False,
                )
            except (smtplib.SMTPException, OSError):
                logger.exception(
                    "Could not email task status notification %s to user %s",
                    notification.id,
                    recipient.pk,
                )
        else:
            logger.warning(
                "Could not email task status notification %s: user %s has no email address",
                notification.id,
                recipient.pk,
            )

        try:
            async_to_sync(channel_layer.group_send)(
                user_notification_group(recipient.pk),
                {
                    "type": "task.status_changed",
                    "id": notification.id,
                    "message": message,
                    "created_at": notification.created_at.strftime("%d %b %H:%M"),
                },
            )
        except RedisError:
            logger.exception(
                "Could not publish task status notification %s to user %s",
                notification.id,
                recipient.pk,
            )
