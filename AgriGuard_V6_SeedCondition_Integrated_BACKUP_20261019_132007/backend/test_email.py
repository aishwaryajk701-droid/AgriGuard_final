
import asyncio
import os
from email.message import EmailMessage

import aiosmtplib
from dotenv import load_dotenv

load_dotenv()

async def main():
    sender = os.getenv("SMTP_EMAIL")
    password = os.getenv("SMTP_APP_PASSWORD", "").replace(" ", "")

    if not sender or not password:
        raise RuntimeError(
            "SMTP_EMAIL or SMTP_APP_PASSWORD is missing from .env"
        )

    message = EmailMessage()
    message["Subject"] = "AgriGuard Email Test"
    message["From"] = sender
    message["To"] = sender
    message.set_content(
        "Success! AgriGuard can send email through Gmail."
    )

    await aiosmtplib.send(
        message,
        hostname=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        port=int(os.getenv("SMTP_PORT", "587")),
        start_tls=True,
        username=sender,
        password=password,
        timeout=20,
    )

    print("Email sent successfully. Check your inbox and spam folder.")

if __name__ == "__main__":
    asyncio.run(main())
