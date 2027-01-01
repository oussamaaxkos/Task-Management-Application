from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .notifications import user_notification_group


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope["user"]
        if not user.is_authenticated:
            await self.close(code=4401)
            return

        self.group_name = user_notification_group(user.id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def task_status_changed(self, event):
        await self.send_json(
            {
                "id": event["id"],
                "message": event["message"],
                "created_at": event["created_at"],
                "is_read": False,
            }
        )
