import asyncio
import json
import websockets

PORT = 8765


async def handler(websocket):
    """Runs once for every phone that connects."""
    print("Phone connected")
    # TODO 1: loop over incoming messages with: async for message in websocket:
    #         (each `message` is a string sent by the phone)
    async for message in websocket:
        msg = json.loads(message)
    # TODO 2: inside the loop, turn the string into a dict with json.loads(message)
    # TODO 3: print the dict so you can see it in the terminal
        print(msg)
    print("Phone disconnected")


async def main():
    # TODO 4: start the server with:
    #         async with websockets.serve(handler, "0.0.0.0", PORT):
    #             await asyncio.Future()   # run forever
    async with websockets.serve(handler, "0.0.0.0", PORT):
        await asyncio.Future()



if __name__ == "__main__":
    asyncio.run(main())