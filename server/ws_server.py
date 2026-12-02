import asyncio
import json
import websockets
from mouse import move_cursor, click, right_click, scroll, type_text, press_key

PORT = 8765

# TODO 1: ở đầu file, import hàm: from mouse import move_cursor
#         (ws_server.py và mouse.py cùng nằm trong server/ nên import được)


async def handler(websocket):
    """Runs once for every phone that connects."""
    print("Phone connected")
    # TODO 1: loop over incoming messages with: async for message in websocket:
    #         (each `message` is a string sent by the phone)
    async for message in websocket:
        msg = json.loads(message)
    # TODO 2: inside the loop, turn the string into a dict with json.loads(message)
    # TODO 3: print the dict so you can see it in the terminal

        # TODO 2: trong hàm xử lý tin nhắn, bạn đã có json.loads(...) cho "hello".
#         Thêm nhánh: nếu data["type"] == "move" thì print dx và dy.
# Hint: dùng data["dx"] và data["dy"]. Nếu in ra quá nhanh khó đọc, đó là bình thường.
        if msg["type"] == "move":
        

            if isinstance(msg["dx"], (int, float)) and isinstance(msg["dy"], (int, float)):
                move_cursor(msg["dx"], msg["dy"])
        elif msg["type"] == "click":
            count = msg.get("count", 1)
            click(count)
        elif msg["type"] == "rightclick": 
            right_click()
        elif msg["type"] == "scroll":
            scroll(msg["dx"], msg["dy"])
        elif msg["type"] == "text":
            text = msg.get("text")
            if isinstance(text, str) and len(text) <= 50:
                    type_text(text, msg.get("mods", []))
        elif msg["type"] == "key":
            press_key(msg.get("name", ""), msg.get("mods", []))


    print("Phone disconnected")

# TODO 10: import thêm right_click
# TODO 11: thêm nhánh elif msg["type"] == "rightclick": right_click()
async def main():
    # TODO 4: start the server with:
    #         async with websockets.serve(handler, "0.0.0.0", PORT):
    #             await asyncio.Future()   # run forever
    async with websockets.serve(handler, "0.0.0.0", PORT):
        await asyncio.Future()



if __name__ == "__main__":
    asyncio.run(main())