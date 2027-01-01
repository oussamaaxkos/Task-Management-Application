from django.contrib import admin
from django.urls import include, path

from tasks.views import (
    chat,
    chat_messages,
    dashboard,
    delete_task,
    invite,
    mark_notifications_read,
    notification_list,
    respond_invitation,
    update_status,
    user_photo,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", dashboard, name="dashboard"),
    path("tasks/<int:task_id>/status/", update_status, name="update_status"),
    path("notifications/", notification_list, name="notification_list"),
    path("notifications/read/", mark_notifications_read, name="mark_notifications_read"),
    path("tasks/<int:task_id>/delete/", delete_task, name="delete_task"),
    path("tasks/<int:task_id>/invite/", invite, name="invite"),
    path("tasks/<int:task_id>/chat/", chat, name="chat"),
    path("tasks/<int:task_id>/chat/messages/", chat_messages, name="chat_messages"),
    path("invitations/<int:invitation_id>/", respond_invitation, name="respond_invitation"),
    path("users/<int:user_id>/photo/", user_photo, name="user_photo"),
    path("accounts/", include("accounts.urls")),
]
