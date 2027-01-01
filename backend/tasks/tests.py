from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Invitation, Notification, Task


@override_settings(
    CHANNEL_LAYERS={
        "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
    },
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class DashboardTest(TestCase):
    def test_login_is_required(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)

    def test_shared_task_status_change_notifies_other_collaborator(self):
        user_model = get_user_model()
        owner = user_model.objects.create_user(username="owner", password="password")
        collaborator = user_model.objects.create_user(
            username="collaborator",
            email="collaborator@example.com",
            password="password",
        )
        task = Task.objects.create(title="Prepare report", owner=owner)
        Invitation.objects.create(task=task, invited_user=collaborator, accepted=True)
        self.client.force_login(owner)

        channel_layer = get_channel_layer()
        channel_name = async_to_sync(channel_layer.new_channel)()
        group_name = f"user-notifications-{collaborator.id}"
        async_to_sync(channel_layer.group_add)(group_name, channel_name)

        response = self.client.post(
            reverse("update_status", args=[task.id]),
            {"status": "completed"},
        )

        event = async_to_sync(channel_layer.receive)(channel_name)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(event["type"], "task.status_changed")
        self.assertEqual(
            event["message"],
            'owner changed "Prepare report" to Completed.',
        )
        self.assertEqual(event["id"], Notification.objects.get(recipient=collaborator).id)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["collaborator@example.com"])
        self.assertIn("to Completed", mail.outbox[0].body)

    def test_notification_list_and_mark_read_are_user_scoped(self):
        user_model = get_user_model()
        owner = user_model.objects.create_user(username="owner", password="password")
        recipient = user_model.objects.create_user(username="recipient", password="password")
        other_user = user_model.objects.create_user(username="other", password="password")
        task = Task.objects.create(title="Prepare report", owner=owner)
        notification = Notification.objects.create(
            recipient=recipient,
            task=task,
            message='owner changed "Prepare report" to In Progress.',
        )
        other_notification = Notification.objects.create(
            recipient=other_user,
            task=task,
            message='owner changed "Prepare report" to Completed.',
        )
        self.client.force_login(recipient)

        response = self.client.get(reverse("notification_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["unread_count"], 1)
        self.assertEqual(len(response.json()["notifications"]), 1)
        self.assertEqual(response.json()["notifications"][0]["id"], notification.id)

        response = self.client.post(reverse("mark_notifications_read"))
        notification.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(notification.is_read)
        other_notification.refresh_from_db()
        self.assertFalse(other_notification.is_read)