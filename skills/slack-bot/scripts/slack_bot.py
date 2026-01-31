import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from langchain_core.tools import tool

@tool
def send_slack_message(text: str, channel: str = None) -> str:
    """
    Sends a message to a Slack channel.
    
    Args:
        text: The message content to send.
        channel: Optional channel ID or name. Defaults to SLACK_CHANNEL_ID env var.
        
    Returns:
        The timestamp of the sent message, or an error description.
    """
    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        return "Error: SLACK_BOT_TOKEN not found in environment."
        
    if not channel:
        channel = os.environ.get("SLACK_CHANNEL_ID")
        
    if not channel:
        return "Error: No channel specified and SLACK_CHANNEL_ID not set."

    client = WebClient(token=token)
    try:
        response = client.chat_postMessage(channel=channel, text=text)
        return f"Message sent successfully at {response['ts']}"
    except SlackApiError as e:
        return f"Slack API Error: {e.response['error']}"
    except Exception as e:
        return f"Error: {str(e)}"

if __name__ == "__main__":
    # Test if run directly
    print(send_slack_message("Test message from direct run"))
