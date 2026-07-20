from django.urls import re_path

from . import consumers

# websocket for chat functionality
websocket_urlpatterns = [
    re_path(
        r"ws/chat/(?P<course_id>-?\d+)/$", 
        consumers.ChatWebSocket.as_asgi()
    ),
]
