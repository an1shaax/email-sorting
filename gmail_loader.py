from googleapiclient.discovery import build
from gmail_auth import authenticate_gmail
import base64


SCOPES=["https://www.googleapis.com/auth/gmail.modify"]

def load_emails(max_email=10):
    creds=authenticate_gmail()
    service=build("gmail","v1",credentials=creds)


    results=service.users().messages().list(
        userId="me",
        maxResults=max_email,
        labelIds=["INBOX"]
    ).execute()



    

    messages=results.get("messages",[])
    emails=[]

    for msg in messages:
        msg_data=service.users().messages().get(
            userId="me",
            id=msg["id"],
            format="full"
        ).execute()


        headers=msg_data["payload"]["headers"]
        subject="No Subject"
        from_email="Unknown"
        body=""

        for h in headers:
         if h["name"]=="Subject":
            subject=h["value"]
         elif h["name"]=="From":
            from_email=h["value"]

        payload=msg_data["payload"]


        if "parts" in msg_data["payload"]:
         for part in msg_data["payload"]["parts"]:
            if part["mimeType"] in ["text/plain","text/html"]:
                data=part["body"].get("data")
                if data:
                    body=base64.urlsafe_b64decode(data).decode("utf-8",errors="ignore")
                    break
        else:
            data=payload["body"].get("data")
            if data:
                body=base64.urlsafe_b64decode(data).decode("utf-8",errors="ignore")
                

        emails.append({
                "id":msg["id"],
                "from":from_email,
                "subject":subject,
                "body":body[:500]
                    
                })
                

    return emails,service

def delete_email(service, message_id):
    """
    Moves an email to TRASH
    """
    service.users().messages().modify(
        userId="me",
        id=message_id,
        body={
            "addLabelIds": ["TRASH"]
        }
    ).execute()
