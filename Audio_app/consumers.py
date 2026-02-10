import json
from channels.generic.websocket import AsyncWebsocketConsumer

class AudioConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        # Initialize a file to store the stream for this session
        self.file_path = f"stream_{self.scope['client'][1]}.webm"
        self.file = open(self.file_path, "wb")

    async def disconnect(self, close_code):
        if hasattr(self, 'file'):
            self.file.close()

    async def receive(self, text_data=None, bytes_data=None):
        if bytes_data:
            # Write binary chunk to file immediately
            self.file.write(bytes_data)

            #     print in terminal
            print(f"Received audio chunk: {len(bytes_data)} bytes")


            self.file.flush()