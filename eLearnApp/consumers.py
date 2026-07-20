import json

from channels.generic.websocket import AsyncWebsocketConsumer

class ChatWebSocket(AsyncWebsocketConsumer):
    # connect and join chat room
    async def connect(self):
        self.room = self.scope["url_route"]["kwargs"]["course_id"]
        self.room_group = "chat_%s" % self.room

        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    # disconnect and leave chat room
    async def disconnect (self, close_code):
        await self.channel_layer.group_discard(self.room_group, self.channel_name)

    # receive message from websocket and send to group
    async def receive(self, text_data):
        json_text = json.loads(text_data)
        msg = json_text["message"]

        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "live_chat",
                "message": msg,
                "sender": self.scope["user"].username
            }
            )
    
    # receive message from group and send to websocket
    async def live_chat(self, event):
        msg = event["message"]
        user = event["sender"]

        await self.send(text_data=json.dumps({"message": f"{user}: {msg}"}))


