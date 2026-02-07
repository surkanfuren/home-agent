import asyncio
import json
import sys
import os
from dotenv import load_dotenv
import speech_recognition as sr
import pyttsx3
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

recognizer = sr.Recognizer()
tts = pyttsx3.init()

client = Anthropic()

mcp_session: ClientSession | None = None
available_tools: list[dict] = []


async def call_mcp_tool(name: str, arguments: dict) -> str:
    """Call a tool on the MCP server."""
    if mcp_session is None:
        return "Error: Not connected to MCP server"

    try:
        result = await mcp_session.call_tool(name, arguments)
        # Extract text from result
        if result.content:
            return result.content[0].text if hasattr(result.content[0], 'text') else str(result.content[0])
        return "Done"
    except Exception as e:
        return f"Error: {str(e)}"


def speak(text: str) -> None:
    """Convert text to speech."""
    print(f"Assistant: {text}")
    tts.say(text)
    tts.runAndWait()


def listen() -> str | None:
    """Listen for voice input and return transcribed text."""
    with sr.Microphone() as source:
        print("\nListening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            text = recognizer.recognize_google(audio)
            print(f"You: {text}")
            return text
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
            print(f"Speech recognition error: {e}")
            return None


async def process_message(user_message: str, conversation: list) -> str:
    """Send message to Claude and process tool calls via MCP."""
    conversation.append({"role": "user", "content": user_message})

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system="""You are a helpful home assistant that controls smart home devices.
Be concise in your responses since they will be spoken aloud.
When the user asks to do something, use the appropriate tools.
For launching TV apps, common package names are:
- YouTube: com.google.android.youtube.tv
- Netflix: com.netflix.ninja
- Prime Video: com.amazon.amazonvideo.livingroom
- Disney+: com.disney.disneyplus
- Plex: com.plexapp.android
- Spotify: com.spotify.tv.android

If you need to launch an app and don't know the package name, use the 'tv_list_apps' tool to find the installed packages first.

If the user asks to switch to PS5 or FIFA, use the 'tv_switch_to_ps5' tool.

If the user asks to switch to channels, use the 'tv_switch_to_channels' tool.
""",
            tools=available_tools,
            messages=conversation,
        )

        if response.stop_reason == "tool_use":
            tool_results = []
            assistant_content = response.content

            for block in response.content:
                if block.type == "tool_use":
                    # Call tool via MCP
                    result = await call_mcp_tool(block.name, block.input)
                    print(f"  [Tool: {block.name}] -> {result}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            conversation.append({"role": "assistant", "content": assistant_content})
            conversation.append({"role": "user", "content": tool_results})
        else:
            text_response = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text_response += block.text

            conversation.append({"role": "assistant", "content": response.content})
            return text_response


async def main_loop():
    """Main voice agent loop."""
    conversation = []

    while True:
        try:
            # We need to run the blocking listen() in an executor to avoid blocking the asyncio loop
            # Otherwise the MCP connection (which relies on asyncio) might time out or behave unexpectedly
            user_input = await asyncio.to_thread(listen)
            
            if user_input is None:
                continue

            response = await process_message(user_input, conversation)
            if response:
                # Also run speak in a thread to be safe, though tts.runAndWait is blocking
                await asyncio.to_thread(speak, response)

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            await asyncio.to_thread(speak, "Sorry, something went wrong.")


async def main():
    """Entry point."""
    global mcp_session, available_tools
    
    print("Home Agent starting...")
    print("=" * 50)

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
    )

    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                mcp_session = session
                await session.initialize()
                
                # Discover tools from server
                tools_response = await session.list_tools()
                
                # Convert MCP tools to Anthropic tool format
                available_tools = []
                for tool in tools_response.tools:
                    available_tools.append({
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": tool.inputSchema,
                    })
                
                print("Connected to MCP server")
                print(f"Discovered {len(available_tools)} tools from MCP server")
                for tool in available_tools:
                    print(f"  - {tool['name']}")
                
                print("=" * 50)
                print("Ready. Speak a command or press Ctrl+C to exit.\n")
                
                await main_loop()
                
    except Exception as e:
        print(f"Failed to connect to MCP server connection error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
