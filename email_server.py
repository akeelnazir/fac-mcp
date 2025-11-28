#!/usr/bin/env python3

import asyncio
import os
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header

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