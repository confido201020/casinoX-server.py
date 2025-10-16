import asyncio
import websockets
import json

connected_users = {}  # username -> websocket
user_data = {}        # username -> {password, balance}
admin_socket = None   # link to admin websocket

async def handle_user(websocket, path):
    global admin_socket
    try:
        async for message in websocket:
            data = json.loads(message)
            action = data.get("action")

            # 🔐 Signup
            if action == "signup":
                username = data["username"]
                password = data["password"]
                if username in user_data:
                    await websocket.send(json.dumps({"status": "error", "message": "Username already exists"}))
                else:
                    user_data[username] = {"password": password, "balance": 0}
                    connected_users[username] = websocket
                    await websocket.send(json.dumps({"status": "success", "message": "Account created"}))
                    if admin_socket:
                        await admin_socket.send(json.dumps({"type": "new_user", "username": username}))

            # 🔓 Login
            elif action == "login":
                username = data["username"]
                password = data["password"]
                if username in user_data and user_data[username]["password"] == password:
                    connected_users[username] = websocket
                    await websocket.send(json.dumps({
                        "status": "success",
                        "message": "Login successful",
                        "balance": user_data[username]["balance"]
                    }))
                    if admin_socket:
                        await admin_socket.send(json.dumps({"type": "login", "username": username}))
                else:
                    await websocket.send(json.dumps({"status": "error", "message": "Invalid credentials"}))

            # 💰 Deposit / Withdraw
            elif action in ["deposit", "withdraw"]:
                username = data["username"]
                amount = data["amount"]
                if username in user_data:
                    if action == "deposit":
                        user_data[username]["balance"] += amount
                    elif action == "withdraw" and user_data[username]["balance"] >= amount:
                        user_data[username]["balance"] -= amount
                    await websocket.send(json.dumps({
                        "status": "success",
                        "balance": user_data[username]["balance"]
                    }))
                    # notify admin
                    if admin_socket:
                        await admin_socket.send(json.dumps({
                            "type": "balance_update",
                            "username": username,
                            "balance": user_data[username]["balance"]
                        }))
                else:
                    await websocket.send(json.dumps({"status": "error", "message": "User not found"}))

            # 🔒 Blocked by admin
            elif action == "blocked":
                await websocket.send(json.dumps({"status": "error", "message": "Account blocked"}))

    except websockets.exceptions.ConnectionClosed:
        for u, ws in connected_users.items():
            if ws == websocket:
                del connected_users[u]
                break

async def main():
    async with websockets.serve(handle_user, "0.0.0.0", 8080):
        print("✅ User WebSocket running on ws://0.0.0.0:8080")
        await asyncio.Future()

asyncio.run(main())