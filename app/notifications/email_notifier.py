"""Email notification system for Gossip Stalker application"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional, Dict, Any, Union
from pathlib import Path
from datetime import datetime
import jinja2

from ..utils.logger import GossipStalkerLogger
from ..utils.exceptions import NotificationException
from ..utils.config import ConfigManager


class EmailNotifier:
    """Email notification service"""
    
    def __init__(self, smtp_server: str = None, smtp_port: int = None,
                 username: str = None, password: str = None,
                 use_tls: bool = True, use_ssl: bool = False):
        self.logger = GossipStalkerLogger().get_logger('email_notifier')
        self.config = ConfigManager().load_config()
        
        # SMTP configuration
        self.smtp_server = smtp_server or 'smtp.gmail.com'
        self.smtp_port = smtp_port or (587 if use_tls else 465 if use_ssl else 25)
        self.username = username or ''
        self.password = password or ''
        self.use_tls = use_tls
        self.use_ssl = use_ssl
        
        # Email settings
        self.from_email = self.username
        self.from_name = 'Gossip Stalker'
        
        # Template engine
        template_dir = Path(__file__).parent / 'templates'
        template_dir.mkdir(exist_ok=True)
        
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(template_dir)),
            autoescape=jinja2.select_autoescape(['html', 'xml'])
        )
        
        self.logger.info("Email notifier initialized")
    
    def _create_smtp_connection(self) -> smtplib.SMTP:
        """Create SMTP connection"""
        try:
            if self.use_ssl:
                context = ssl.create_default_context()
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, context=context)
            else:
                server = smtplib.SMTP(self.smtp_server, self.smtp_port)
                
                if self.use_tls:
                    context = ssl.create_default_context()
                    server.starttls(context=context)
            
            if self.username and self.password:
                server.login(self.username, self.password)
            
            return server
            
        except Exception as e:
            self.logger.error(f"Failed to create SMTP connection: {e}")
            raise NotificationException(f"SMTP connection failed: {e}")
    
    def _create_message(self, to_emails: List[str], subject: str,
                       text_content: str = None, html_content: str = None,
                       cc_emails: List[str] = None, bcc_emails: List[str] = None,
                       attachments: List[Dict[str, Any]] = None) -> MIMEMultipart:
        """Create email message"""
        message = MIMEMultipart('alternative')
        
        # Set headers
        message['From'] = f"{self.from_name} <{self.from_email}>"
        message['To'] = ', '.join(to_emails)
        message['Subject'] = subject
        
        if cc_emails:
            message['Cc'] = ', '.join(cc_emails)
        
        # Add text content
        if text_content:
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            message.attach(text_part)
        
        # Add HTML content
        if html_content:
            html_part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(html_part)
        
        # Add attachments
        if attachments:
            for attachment in attachments:
                self._add_attachment(message, attachment)
        
        return message
    
    def _add_attachment(self, message: MIMEMultipart, attachment: Dict[str, Any]) -> None:
        """Add attachment to message"""
        try:
            file_path = attachment.get('file_path')
            filename = attachment.get('filename')
            content_type = attachment.get('content_type', 'application/octet-stream')
            
            if not file_path or not Path(file_path).exists():
                self.logger.warning(f"Attachment file not found: {file_path}")
                return
            
            with open(file_path, 'rb') as f:
                part = MIMEBase(*content_type.split('/'))
                part.set_payload(f.read())
            
            encoders.encode_base64(part)
            
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {filename or Path(file_path).name}'
            )
            
            message.attach(part)
            
        except Exception as e:
            self.logger.error(f"Failed to add attachment: {e}")
    
    def _render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Render email template"""
        try:
            template = self.jinja_env.get_template(template_name)
            return template.render(**context)
        except jinja2.TemplateNotFound:
            self.logger.warning(f"Template not found: {template_name}")
            return ''
        except Exception as e:
            self.logger.error(f"Template rendering error: {e}")
            return ''
    
    def send_email(self, to_emails: Union[str, List[str]], subject: str,
                   text_content: str = None, html_content: str = None,
                   cc_emails: Union[str, List[str]] = None,
                   bcc_emails: Union[str, List[str]] = None,
                   attachments: List[Dict[str, Any]] = None,
                   template_name: str = None,
                   template_context: Dict[str, Any] = None) -> bool:
        """Send email notification"""
        try:
            # Normalize email lists
            if isinstance(to_emails, str):
                to_emails = [to_emails]
            if isinstance(cc_emails, str):
                cc_emails = [cc_emails]
            if isinstance(bcc_emails, str):
                bcc_emails = [bcc_emails]
            
            # Render template if provided
            if template_name and template_context:
                if not html_content:
                    html_content = self._render_template(template_name, template_context)
                if not text_content:
                    # Try to render text version
                    text_template = template_name.replace('.html', '.txt')
                    text_content = self._render_template(text_template, template_context)
            
            # Create message
            message = self._create_message(
                to_emails=to_emails,
                subject=subject,
                text_content=text_content,
                html_content=html_content,
                cc_emails=cc_emails,
                bcc_emails=bcc_emails,
                attachments=attachments
            )
            
            # Get all recipients
            all_recipients = to_emails.copy()
            if cc_emails:
                all_recipients.extend(cc_emails)
            if bcc_emails:
                all_recipients.extend(bcc_emails)
            
            # Send email
            with self._create_smtp_connection() as server:
                server.send_message(message, to_addrs=all_recipients)
            
            self.logger.info(f"Email sent successfully to {len(all_recipients)} recipients")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            raise NotificationException(f"Email sending failed: {e}")
    
    def send_alert_email(self, alert_type: str, message: str,
                        details: Dict[str, Any] = None,
                        recipients: List[str] = None) -> bool:
        """Send alert email"""
        if not recipients:
            recipients = ['admin@example.com']  # Default admin email
        
        subject = f"Gossip Stalker Alert: {alert_type}"
        
        context = {
            'alert_type': alert_type,
            'message': message,
            'details': details or {},
            'timestamp': datetime.now(),
            'app_name': 'Gossip Stalker'
        }
        
        return self.send_email(
            to_emails=recipients,
            subject=subject,
            template_name='alert.html',
            template_context=context
        )
    
    def send_daily_report_email(self, report_data: Dict[str, Any],
                               recipients: List[str] = None) -> bool:
        """Send daily report email"""
        if not recipients:
            recipients = ['admin@example.com']  # Default admin email
        
        report_date = report_data.get('date', datetime.now().date())
        subject = f"Gossip Stalker Daily Report - {report_date}"
        
        context = {
            'report_data': report_data,
            'report_date': report_date,
            'app_name': 'Gossip Stalker'
        }
        
        return self.send_email(
            to_emails=recipients,
            subject=subject,
            template_name='daily_report.html',
            template_context=context
        )
    
    def send_error_notification(self, error_type: str, error_message: str,
                               stack_trace: str = None,
                               recipients: List[str] = None) -> bool:
        """Send error notification email"""
        if not recipients:
            recipients = ['admin@example.com']  # Default admin email
        
        subject = f"Gossip Stalker Error: {error_type}"
        
        context = {
            'error_type': error_type,
            'error_message': error_message,
            'stack_trace': stack_trace,
            'timestamp': datetime.now(),
            'app_name': 'Gossip Stalker'
        }
        
        return self.send_email(
            to_emails=recipients,
            subject=subject,
            template_name='error_notification.html',
            template_context=context
        )
    
    def send_profile_update_notification(self, profile_updates: List[Dict[str, Any]],
                                       recipients: List[str] = None) -> bool:
        """Send profile update notification"""
        if not recipients:
            recipients = ['admin@example.com']  # Default admin email
        
        if not profile_updates:
            return True
        
        subject = f"Gossip Stalker: {len(profile_updates)} Profile Updates"
        
        context = {
            'profile_updates': profile_updates,
            'update_count': len(profile_updates),
            'timestamp': datetime.now(),
            'app_name': 'Gossip Stalker'
        }
        
        return self.send_email(
            to_emails=recipients,
            subject=subject,
            template_name='profile_updates.html',
            template_context=context
        )
    
    def send_system_status_email(self, status_data: Dict[str, Any],
                                recipients: List[str] = None) -> bool:
        """Send system status email"""
        if not recipients:
            recipients = ['admin@example.com']  # Default admin email
        
        status = status_data.get('overall_status', 'Unknown')
        subject = f"Gossip Stalker System Status: {status}"
        
        context = {
            'status_data': status_data,
            'overall_status': status,
            'timestamp': datetime.now(),
            'app_name': 'Gossip Stalker'
        }
        
        return self.send_email(
            to_emails=recipients,
            subject=subject,
            template_name='system_status.html',
            template_context=context
        )
    
    def test_connection(self) -> bool:
        """Test SMTP connection"""
        try:
            with self._create_smtp_connection() as server:
                server.noop()  # Send a no-operation command
            
            self.logger.info("SMTP connection test successful")
            return True
            
        except Exception as e:
            self.logger.error(f"SMTP connection test failed: {e}")
            return False
    
    def send_test_email(self, to_email: str) -> bool:
        """Send test email"""
        subject = "Gossip Stalker - Test Email"
        text_content = "This is a test email from Gossip Stalker notification system."
        html_content = """
        <html>
            <body>
                <h2>Gossip Stalker - Test Email</h2>
                <p>This is a test email from Gossip Stalker notification system.</p>
                <p>If you received this email, the notification system is working correctly.</p>
                <p>Timestamp: {timestamp}</p>
            </body>
        </html>
        """.format(timestamp=datetime.now())
        
        return self.send_email(
            to_emails=[to_email],
            subject=subject,
            text_content=text_content,
            html_content=html_content
        )