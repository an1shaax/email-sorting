from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

def get_gmail_service():
    creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    service = build("gmail", "v1", credentials=creds)
    return service

service = get_gmail_service()


results = service.users().messages().list(
    userId="me",
    maxResults=10,
    labelIds=["INBOX"]
).execute()

messages = results.get("messages", [])

print("📧 Latest emails:\n")

for msg in messages:
    msg_data = service.users().messages().get(
        userId="me",
        id=msg["id"],
        format="metadata",
        metadataHeaders=["Subject", "From"]
    ).execute()

    headers = msg_data["payload"]["headers"]
    subject = "No Subject"
    sender = "Unknown"

    for h in headers:
        if h["name"] == "Subject":
            subject = h["value"]
        if h["name"] == "From":
            sender = h["value"]

    print(f"From: {sender}")
    print(f"Subject: {subject}")
    print("-" * 40)
