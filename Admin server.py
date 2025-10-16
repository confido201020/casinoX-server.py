import asyncio
import websockets
import json

user_server_socket = None
connected_admins = set()

async def handle_admin(websocket, path):
    global user_server_socket
    connected_admins.add(websocket)
    print("✅ Admin connected")

    try:
        async for message in websocket:
            data = json.loads(message)
            action = data.get("action")

            # 📢 Broadcast message to users
            if action == "broadcast" and user_server_socket:
                await user_server_socket.send(json.dumps({
                    "type": "broadcast",
                    "message": data["message"]
                }))

            # ⛔ Block user
            elif action == "block_user" and user_server_socket:
                await user_server_socket.send(json.dumps({
                    "type": "block_user",
                    "username": data["username"]
                }))

    except websockets.exceptions.ConnectionClosed:
        connected_admins.remove(websocket)
        print("⚠️ Admin disconnected")

async def main():
    async with websockets.serve(handle_admin, "0.0.0.0", 8081):
        print("✅ Admin WebSocket running on ws://0.0.0.0:8081")
        await asyncio.Future()

asyncio.run(main())