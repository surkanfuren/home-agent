"""
Home Agent MCP Server

Exposes device controls as MCP tools for LLM agents.
"""

import time
from mcp.server.fastmcp import FastMCP

from config import config
from devices import AndroidTVADB

# Initialize MCP server
mcp = FastMCP("home-agent")

# Initialize devices
tv = AndroidTVADB(serial=config.tv.serial, adb_path=config.tv.adb_path)


# ---------- TV Navigation Tools ----------


@mcp.tool()
def tv_home() -> str:
    """Press the Home button on the TV."""
    tv.home()
    return "Pressed Home"


@mcp.tool()
def tv_back() -> str:
    """Press the Back button on the TV."""
    tv.back()
    return "Pressed Back"


@mcp.tool()
def tv_navigate(direction: str) -> str:
    """
    Navigate on the TV using directional buttons.

    Args:
        direction: One of 'up', 'down', 'left', 'right'
    """
    direction = direction.lower()
    actions = {
        "up": tv.up,
        "down": tv.down,
        "left": tv.left,
        "right": tv.right,
    }
    if direction not in actions:
        return f"Invalid direction: {direction}. Use up, down, left, or right."
    actions[direction]()
    return f"Navigated {direction}"


@mcp.tool()
def tv_ok() -> str:
    """Press OK/Select button on the TV (confirms selection)."""
    tv.ok()
    return "Pressed OK"


@mcp.tool()
def tv_menu() -> str:
    """Press the Menu button on the TV."""
    tv.menu()
    return "Pressed Menu"


# ---------- TV Media Controls ----------


@mcp.tool()
def tv_volume(action: str) -> str:
    """
    Control TV volume.

    Args:
        action: One of 'up', 'down', 'mute'
    """
    action = action.lower()
    actions = {
        "up": tv.volume_up,
        "down": tv.volume_down,
        "mute": tv.mute,
    }
    if action not in actions:
        return f"Invalid action: {action}. Use up, down, or mute."
    actions[action]()
    return f"Volume {action}"


@mcp.tool()
def tv_play_pause() -> str:
    """Toggle play/pause on the TV."""
    tv.play_pause()
    return "Toggled play/pause"


@mcp.tool()
def tv_power() -> str:
    """Toggle TV power (on/off)."""
    tv.power()
    return "Toggled power"


# ---------- TV App Controls ----------


@mcp.tool()
def tv_list_apps() -> str:
    """List third-party apps installed on the TV."""
    return tv.list_third_party_packages()


@mcp.tool()
def tv_launch_app(package: str) -> str:
    """
    Launch an app on the TV.

    Args:
        package: Android package name (e.g., 'com.google.android.youtube.tv')
        If you don't know the package name, use tv_list_apps first.
    """
    tv.launch(package)
    return f"Launched {package}"


@mcp.tool()
def tv_input_text(text: str) -> str:
    """
    Type text on the TV (useful for search fields).

    Args:
        text: The text to type
    """
    tv.text(text)
    return f"Typed: {text}"


# ---------- TV State Queries ----------


@mcp.tool()
def tv_get_foreground() -> str:
    """
    Get the currently focused app/activity on the TV.
    Use this to see what is currently on the screen.
    """
    return tv.foreground_activity()


@mcp.tool()
def tv_get_media_sessions() -> str:
    """Get information about active media sessions on the TV."""
    return tv.media_sessions()


@mcp.tool()
def tv_get_screen_state() -> str:
    """Check if the TV screen is on or off."""
    return tv.screen_state()


# ---------- TV Channel Controls ----------

@mcp.tool()
def tv_switch_to_channels() -> str:
    """
    Switch TV to channels.
    Use this when the user asks to switch to channels.
    """
    tv.switch_to_channels()
    return "Switched to channels"

@mcp.tool()
def tv_switch_to_ps5() -> str:
    """
    Switch TV input to PlayStation 5.
    (Opens Input menu -> Navigates to PS5 -> Selects).
    """
    foreground = tv.foreground_activity()
    is_tv = "com.tcl.tv" in foreground
    
    tv.input_source()
    time.sleep(2)
    
    if is_tv:
        tv.right()
    else:
        tv.right()
        time.sleep(0.2)
        tv.right()
        time.sleep(0.2)
        tv.right()

    time.sleep(0.5)
    tv.ok()
    time.sleep(25)
    tv.ok()
    time.sleep(4)
    tv.right()
    time.sleep(0.5)
    tv.ok()
    
    return "Switched to PS5"



@mcp.tool()
def tv_connect() -> str:
    """Connect to the TV via ADB."""
    tv.connect()
    return f"Connected to {config.tv.serial}"


@mcp.tool()
def tv_reconnect() -> str:
    """Reconnect to the TV (disconnect, restart ADB server, reconnect)."""
    tv.reconnect_clean()
    return f"Reconnected to {config.tv.serial}"


if __name__ == "__main__":
    mcp.run()
