import json
import traceback
import streamlit as st
import os
import requests

# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# from email.mime.base import MIMEBase
# from email import encoders
# from google.oauth2.service_account import Credentials
# from googleapiclient.discovery import build
# import base64

def send_webhook(webhook_url, payload):
    """Sends a POST request to the specified webhook URL."""
    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
        return True
    except Exception as e:
        st.error(f"Failed to send webhook: {e}")
        return False

# def send_email_with_gmail(report_filename, report_content, recipient_email, email_subject):
#     """Sends an email with the report attached using the Gmail API."""
#     try:
#         # Load credentials from Streamlit secrets as a dictionary
#         creds_info = dict(st.secrets["gmail_creds"])
#         
#         # The email address to send on behalf of (service account email)
#         # We assume the user has set up domain-wide delegation for this service account
#         service_account_email = creds_info['client_email']
# 
#         creds = Credentials.from_service_account_info(
#             creds_info,
#             scopes=['https://www.googleapis.com/auth/gmail.send'],
#             subject=service_account_email # The email address to impersonate
#         )
# 
#         service = build('gmail', 'v1', credentials=creds)
# 
#         # Create the email message
#         message = MIMEMultipart()
#         message['to'] = recipient_email
#         message['from'] = service_account_email # Sending from the service account email
#         message['subject'] = email_subject
# 
#         # Email body
#         body = MIMEText("Please find the attached preliminary viability report.", 'plain')
#         message.attach(body)
# 
#         # Attach the report file
#         part = MIMEBase('application', 'octet-stream')
#         part.set_payload(report_content.encode('utf-8'))
#         encoders.encode_base64(part)
#         part.add_header(
#             'Content-Disposition',
#             f'attachment; filename="{os.path.basename(report_filename)}"',
#         )
#         message.attach(part)
# 
#         # Encode the message
#         encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
#         create_message = {'raw': encoded_message}
# 
#         # Send the email
#         send_message = (service.users().messages().send(userId='me', body=create_message).execute())
#         st.info(f"Report successfully sent to {recipient_email}. Message ID: {send_message['id']}")
#         return True
# 
#     except Exception as e:
#         st.error(f"Failed to send email. See console for details.")
#         print("--- DETAILED ERROR ---")
#         print(f"Error type: {type(e)}")
#         print(f"Error details: {e}")
#         traceback.print_exc()
#         print("----------------------")
#         return False