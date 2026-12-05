"""Run this ONCE on your own computer to let the server upload to your YouTube channel.

1. Put the client_secret.json you downloaded from Google Cloud next to this file.
2. Run:  pip install google-auth-oauthlib   then   python get_youtube_token.py
3. A browser opens: choose the Google account that owns your YouTube channel and allow access.
4. Copy the three lines it prints into Cloud Run as environment variables.
Keep these values secret, like a password.
"""
import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly"]

flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.load(open("client_secret.json"))
client = info.get("installed") or info.get("web")
print("\nCopy these into Cloud Run:\n")
print("YT_CLIENT_ID=" + client["client_id"])
print("YT_CLIENT_SECRET=" + client["client_secret"])
print("YT_REFRESH_TOKEN=" + creds.refresh_token)
