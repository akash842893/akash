from abc import ABC, abstractmethod
from backend.config import logger

class NotificationProvider(ABC):
    """
    Abstract interface for system notifications (SMTP, SMS, Webhooks).
    """
    @abstractmethod
    def send_notification(self, subject: str, message: str, recipient: str = None) -> bool:
        pass

class ConsoleNotificationProvider(NotificationProvider):
    """
    Placeholder/fallback notification provider that logs alert messages.
    """
    def send_notification(self, subject: str, message: str, recipient: str = None) -> bool:
        recip = recipient or "SRE Duty Engineer"
        logger.info(f"[CONSOLE NOTIFICATION] To: {recip} | Subject: {subject} | Body: {message}")
        return True

class SMTPNotificationProvider(NotificationProvider):
    """
    SMTP-based email provider (stubbed configuration, ready for production settings).
    """
    def __init__(self, smtp_host: str = None, smtp_port: int = 587, use_tls: bool = True):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.use_tls = use_tls

    def send_notification(self, subject: str, message: str, recipient: str = None) -> bool:
        recip = recipient or "akashdsaiml@gmail.com"
        # STUB: SMTP sending logic can be plugged here
        logger.info(f"[SMTP STUB] Sending email alert to {recip} via host {self.smtp_host or 'localhost'}")
        return True

# Factory helper to load the active provider
def get_notification_provider() -> NotificationProvider:
    # SMTP provider can be loaded dynamically from configuration if SMTP_HOST is active
    return ConsoleNotificationProvider()
