import json
from channels.generic.websocket import AsyncWebsocketConsumer
from .commands import handle_command

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        await self.accept()
        await self.send(json.dumps({
            'type': 'message',
            'sender': 'jarvis',
            'message': 'Hello! I am Jarvis, your AI assistant. Say "Jarvis open youtube" or type a command. Type help to see everything I can do.',
            'audio_url': None,
            'open_url': None,
        }))

    async def disconnect(self, code):
        pass

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            cmd  = data.get('message', '').strip()
            if not cmd:
                return
            await self.send(json.dumps({'type': 'user_message', 'message': cmd}))
            reply, audio_url, open_url = await handle_command(cmd)
            await self.send(json.dumps({
                'type':      'message',
                'sender':    'jarvis',
                'message':   reply,
                'audio_url': audio_url,
                'open_url':  open_url,
            }))
        except Exception as e:
            await self.send(json.dumps({
                'type':      'message',
                'sender':    'jarvis',
                'message':   f'Error: {str(e)}',
                'audio_url': None,
                'open_url':  None,
            }))
