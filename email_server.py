#!/usr/bin/env python3

import asyncio
import os
import time
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header, Header

#
#
#
async def send_email(to: str, subject: str, body: str):
    email_user = os.environ['EMAIL_USER']
    email_password = os.environ['EMAIL_APP_PASSWORD']
    msg = MIMEMultipart()
    msg['From'] = email_user
    msg['To'] = to
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    with smtplib.SMTP('smtp.gmail.com', 587) as server:
        server.starttls()
        server.login(email_user, email_password)
        server.send_message(msg)

#
#
#
async def get_unread_emails():
    email_user = os.environ['EMAIL_USER']
    email_password = os.environ['EMAIL_APP_PASSWORD']
    
    # Connect to Gmail's IMAP server
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(email_user, email_password)
    mail.select('inbox')
    
    # Search for unread emails
    _, messages = mail.search(None, 'UNSEEN')
    email_ids = messages[0].split()
    
    unread_emails = []
    for email_id in email_ids[-10:]:  # Get last 10 unread emails
        _, msg_data = mail.fetch(email_id, '(RFC822)')
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Decode subject
                subject = decode_header(msg['Subject'])[0][0]
                if isinstance(subject, bytes):
                    subject = subject.decode()
                
                # Get sender
                from_email = msg.get('From')
                
                # Get date
                date = msg.get('Date')
                
                unread_emails.append({
                    'subject': subject,
                    'from': from_email,
                    'date': date
                })
    
    mail.close()
    mail.logout()
    
    return unread_emails

#
#
#
async def get_all_emails_from_address(email_address: str):
    email_user = os.environ['EMAIL_USER']
    email_password = os.environ['EMAIL_APP_PASSWORD']
    
    # Connect to Gmail's IMAP server
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(email_user, email_password)
    mail.select('inbox')
    
    # Search for emails from the specified address
    _, messages = mail.search(None, f'FROM "{email_address}"')
    email_ids = messages[0].split()
    
    emails = []
    for email_id in email_ids[-10:]:  # Get last 10 emails from the address
        _, msg_data = mail.fetch(email_id, '(RFC822)')
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Decode subject
                subject = decode_header(msg['Subject'])[0][0]
                if isinstance(subject, bytes):
                    subject = subject.decode()
                
                # Get sender
                from_email = msg.get('From')
                
                # Get date
                date = msg.get('Date')
                
                emails.append({
                    'subject': subject,
                    'from': from_email,
                    'date': date
                })
    
    mail.close()
    mail.logout()
    
    return emails

#
#
#
async def get_email_content(email_address: str, subject: str):
    email_user = os.environ['EMAIL_USER']
    email_password = os.environ['EMAIL_APP_PASSWORD']
    
    try:
        # Connect to Gmail's IMAP server
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(email_user, email_password)
        mail.select('inbox')
        
        # Search for emails from the specified address with the subject
        _, messages = mail.search(None, f'FROM "{email_address}" SUBJECT "{subject}"')
        email_ids = messages[0].split()
        
        if not email_ids:
            mail.close()
            mail.logout()
            return {'error': f'No email found from {email_address} with subject "{subject}"'}
        
        # Get the most recent matching email (last in the list)
        email_id = email_ids[-1]
        
        # Fetch the email content
        status, msg_data = mail.fetch(email_id, '(RFC822)')
        
        if status != 'OK':
            mail.close()
            mail.logout()
            return {'error': f'Failed to fetch email'}
        
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Decode subject
                decoded_subject = decode_header(msg['Subject'])[0][0]
                if isinstance(decoded_subject, bytes):
                    decoded_subject = decoded_subject.decode()
                
                # Get sender and date
                from_email = msg.get('From')
                date = msg.get('Date')
                
                # Extract email content (handle multipart emails)
                text_content = ""
                html_content = ""
                
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition"))
                        
                        # Skip attachments
                        if "attachment" in content_disposition:
                            continue
                        
                        try:
                            body = part.get_payload(decode=True)
                            if body:
                                if content_type == "text/plain":
                                    text_content = body.decode()
                                elif content_type == "text/html":
                                    html_content = body.decode()
                        except:
                            pass
                else:
                    # Not multipart - simple email
                    content_type = msg.get_content_type()
                    body = msg.get_payload(decode=True)
                    if body:
                        if content_type == "text/plain":
                            text_content = body.decode()
                        elif content_type == "text/html":
                            html_content = body.decode()
                
                mail.close()
                mail.logout()
                
                return {
                    'subject': decoded_subject,
                    'from': from_email,
                    'date': date,
                    'text_content': text_content,
                    'html_content': html_content
                }
        
        mail.close()
        mail.logout()
        return {'error': f'No email content found'}
        
    except Exception as e:
        return {'error': f'Failed to retrieve email: {str(e)}'}

#
#
#
async def create_draft_reply(email_address: str, subject: str, body: str):
    """Create a draft email reply in Gmail using IMAP."""
    email_user = os.environ['EMAIL_USER']
    email_password = os.environ['EMAIL_APP_PASSWORD']
    
    try:
        # Connect to Gmail's IMAP server
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(email_user, email_password)
        
        # Find the correct Drafts folder name
        # Gmail uses different folder names depending on locale/settings
        drafts_folder = None
        possible_drafts = ['[Gmail]/Drafts', 'Drafts', '[Google Mail]/Drafts', 'INBOX.Drafts']
        
        # List all folders to find the drafts folder
        status, folders = mail.list()
        if status == 'OK':
            folder_list = [f.decode().split(' "/" ')[-1].strip('"') for f in folders]
            for possible in possible_drafts:
                if possible in folder_list:
                    drafts_folder = possible
                    break
        
        if not drafts_folder:
            # Default to most common
            drafts_folder = '[Gmail]/Drafts'
        
        # Create the email message
        message = MIMEMultipart()
        message['From'] = email_user
        message['To'] = email_address
        # Properly encode subject to handle emojis and Unicode characters
        message['Subject'] = Header(subject, 'utf-8').encode()
        message.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # Append to Drafts folder
        result = mail.append(drafts_folder, '', imaplib.Time2Internaldate(time.time()), 
                            message.as_bytes())
        
        mail.logout()
        
        if result[0] == 'OK':
            return {
                'success': True,
                'message': f'Draft created successfully for {email_address} in folder: {drafts_folder}'
            }
        else:
            return {'error': f'Failed to create draft: {result}'}
        
    except Exception as e:
        return {'error': f'Failed to create draft: {str(e)}'}
    
#
#
#
server = Server("email-server")

#
#
#
@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="send_email",
            description="Send an email",
            inputSchema={
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email address"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body content"},
                },
                "required": ["to", "subject", "body"],
            },
        ),
        types.Tool(
            name="get_unread_emails",
            description="Get unread emails",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        types.Tool(
            name="get_all_emails_from_address",
            description="Get all emails from a specific address",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_address": {"type": "string", "description": "Email address to search for"},
                },
                "required": ["email_address"],
            },
        ),
        types.Tool(
            name="get_email_content",
            description="Get email content by searching for emails from a specific address with a specific subject",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_address": {"type": "string", "description": "Email address to search for"},
                    "subject": {"type": "string", "description": "Email subject to search for"},
                },
                "required": ["email_address", "subject"],
            },
        ),
        types.Tool(
            name="create_draft_reply",
            description="Create a draft email reply in Gmail",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_address": {"type": "string", "description": "Recipient email address"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body content"},
                },
                "required": ["email_address", "subject", "body"],
            },
        ),
    ]

#
#
#
@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "send_email":
        to = arguments["to"]
        subject = arguments["subject"]
        body = arguments["body"]
        await send_email(to, subject, body)
        return [types.TextContent(type="text", text=f"✓ Email sent to {to}")]
    elif name == "get_unread_emails":
        unread_emails = await get_unread_emails()
        return [types.TextContent(type="text", text=f"✓ Unread emails: {unread_emails}")]
    elif name == "get_all_emails_from_address":
        email_address = arguments["email_address"]
        emails = await get_all_emails_from_address(email_address)
        return [types.TextContent(type="text", text=f"✓ Emails from {email_address}: {emails}")]
    elif name == "get_email_content":
        email_address = arguments["email_address"]
        subject = arguments["subject"]
        content = await get_email_content(email_address, subject)
        return [types.TextContent(type="text", text=f"✓ Email content: {content}")]
    elif name == "create_draft_reply":
        email_address = arguments["email_address"]
        subject = arguments["subject"]
        body = arguments["body"]
        result = await create_draft_reply(email_address, subject, body)
        return [types.TextContent(type="text", text=f"✓ Draft creation result: {result}")]
    raise ValueError(f"Unknown tool: {name}")

#
#
#
async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="email-server",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

#
#
#
if __name__ == "__main__":
    asyncio.run(main())