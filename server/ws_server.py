import asyncio
import json
import websockets

from mouse import (move_cursor, click, right_click, scroll, type_text, press_key, mouse_down, drag_move, mouse_up)

PORT = 8765
async def handler(websocket):
    """Runs once for every phone that connects."""
    print("Phone connected")
    dragging = False
    try:
        async for message in websocket:
            msg = json.loads(message)

            if msg["type"] == "move":
                if isinstance(msg["dx"], (int, float)) and isinstance(msg["dy"], (int, float)):
                    move_cursor(msg["dx"], msg["dy"])
            elif msg["type"] == "click":
                click(msg.get("count", 1))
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
            elif msg["type"] == "dragstart":
                mouse_down()
                dragging = True
            elif msg["type"] == "drag":
                if dragging and isinstance(msg["dx"], (int, float)) and isinstance(msg["dy"], (int, float)):
                    drag_move(msg["dx"], msg["dy"])
            elif msg["type"] == "dragend":
                if dragging:
                    mouse_up()
                    dragging = False
    finally:
        # If the phone disconnects mid-drag, release the button so the Mac is not stuck.
        if dragging:
            mouse_up()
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