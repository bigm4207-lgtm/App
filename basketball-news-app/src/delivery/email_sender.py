"""Email sender using SMTP."""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from ..config import config


logger = logging.getLogger(__name__)


class DeliveryError(Exception):
    """Raised when email delivery fails."""
    pass


class EmailSender:
    """Send emails via SMTP."""
    
    def __init__(
        self,
        smtp_server: Optional[str] = None,
        smtp_port: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        use_tls: bool = True,
    ):
        """Initialize the email sender.
        
        Args:
            smtp_server: SMTP server hostname
            smtp_port: SMTP server port
            username: SMTP username (usually email address)
            password: SMTP password or app-specific password
            use_tls: Whether to use TLS encryption
        """
        email_config = config.email_config
        
        self.smtp_server = smtp_server or email_config.get("smtp_server", "smtp.gmail.com")
        self.smtp_port = smtp_port or email_config.get("smtp_port", 587)
        self.username = username or email_config.get("sender_email")
        self.password = password or email_config.get("password")
        self.use_tls = use_tls if use_tls is not None else email_config.get("use_tls", True)
        self.sender_email = self.username
        self.recipient_email = email_config.get("recipient_email")
    
    def send(
        self,
        subject: str,
        html_content: str,
        text_content: str,
        recipient: Optional[str] = None,
        sender: Optional[str] = None,
    ) -> bool:
        """Send an email with both HTML and plain text versions.
        
        Args:
            subject: Email subject line
            html_content: HTML version of the email
            text_content: Plain text version of the email
            recipient: Recipient email address (overrides config)
            sender: Sender email address (overrides config)
        
        Returns:
            True if email was sent successfully
        
        Raises:
            DeliveryError: If email delivery fails
        """
        recipient = recipient or self.recipient_email
        sender = sender or self.sender_email
        
        if not recipient:
            raise DeliveryError("No recipient email configured")
        
        if not sender:
            raise DeliveryError("No sender email configured")
        
        if not self.password:
            raise DeliveryError("No email password configured")
        
        logger.info(f"Sending email to {recipient}")
        
        try:
            # Create message
            msg = self._create_message(
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                sender=sender,
                recipient=recipient,
            )
            
            # Send via SMTP
            self._send_smtp(msg, sender, recipient)
            
            logger.info(f"Email sent successfully to {recipient}")
            return True
            
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            raise DeliveryError(
                "SMTP authentication failed. For Gmail, use an App Password: "
                "https://support.google.com/accounts/answer/185833"
            )
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            raise DeliveryError(f"Failed to send email: {e}")
        except Exception as e:
            logger.error(f"Unexpected error sending email: {e}")
            raise DeliveryError(f"Failed to send email: {e}")
    
    def _create_message(
        self,
        subject: str,
        html_content: str,
        text_content: str,
        sender: str,
        recipient: str,
    ) -> MIMEMultipart:
        """Create a multipart email message.
        
        Args:
            subject: Email subject
            html_content: HTML body
            text_content: Plain text body
            sender: Sender email
            recipient: Recipient email
        
        Returns:
            MIMEMultipart message object
        """
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = recipient
        
        # Attach plain text version first (fallback)
        text_part = MIMEText(text_content, "plain", "utf-8")
        msg.attach(text_part)
        
        # Attach HTML version (preferred)
        html_part = MIMEText(html_content, "html", "utf-8")
        msg.attach(html_part)
        
        return msg
    
    def _send_smtp(
        self,
        msg: MIMEMultipart,
        sender: str,
        recipient: str,
    ) -> None:
        """Send message via SMTP.
        
        Args:
            msg: Email message to send
            sender: Sender email address
            recipient: Recipient email address
        """
        logger.debug(f"Connecting to SMTP server {self.smtp_server}:{self.smtp_port}")
        
        with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            server.ehlo()
            
            if self.use_tls:
                logger.debug("Starting TLS")
                server.starttls()
                server.ehlo()
            
            logger.debug("Logging in to SMTP server")
            server.login(self.username, self.password)
            
            logger.debug("Sending message")
            server.sendmail(sender, recipient, msg.as_string())
    
    def test_connection(self) -> bool:
        """Test SMTP connection without sending an email.
        
        Returns:
            True if connection is successful
        """
        try:
            logger.info(f"Testing connection to {self.smtp_server}:{self.smtp_port}")
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.ehlo()
                
                if self.use_tls:
                    server.starttls()
                    server.ehlo()
                
                if self.username and self.password:
                    server.login(self.username, self.password)
                
                logger.info("SMTP connection test successful")
                return True
                
        except Exception as e:
            logger.error(f"SMTP connection test failed: {e}")
            return False
    
    def send_test_email(self, recipient: Optional[str] = None) -> bool:
        """Send a test email to verify configuration.
        
        Args:
            recipient: Override recipient email
        
        Returns:
            True if test email was sent successfully
        """
        recipient = recipient or self.recipient_email
        
        subject = "Basketball News Digest - Test Email"
        html_content = """
        <html>
        <body>
            <h1>Test Email</h1>
            <p>If you're seeing this, your Basketball News Digest is configured correctly!</p>
            <p>You will receive daily basketball updates at your configured time.</p>
        </body>
        </html>
        """
        text_content = """
        Test Email
        
        If you're seeing this, your Basketball News Digest is configured correctly!
        You will receive daily basketball updates at your configured time.
        """
        
        return self.send(
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            recipient=recipient,
        )
