"""Notification manager for coordinating different notification channels"""

import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from enum import Enum

from .email_notifier import EmailNotifier
from .webhook_notifier import WebhookNotifier
from ..utils.logger import GossipStalkerLogger
from ..utils.exceptions import NotificationException
from ..utils.config import ConfigManager


class NotificationPriority(Enum):
    """Notification priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationChannel(Enum):
    """Available notification channels"""
    EMAIL = "email"
    SLACK = "slack"
    DISCORD = "discord"
    TEAMS = "teams"
    WEBHOOK = "webhook"
    ALL = "all"


class NotificationManager:
    """Central notification management system"""
    
    def __init__(self):
        self.logger = GossipStalkerLogger().get_logger('notification_manager')
        self.config = ConfigManager().load_config()
        
        # Initialize notification services
        self.email_notifier = EmailNotifier()
        self.webhook_notifier = WebhookNotifier()
        
        # Notification settings
        self.enabled_channels = {
            NotificationChannel.EMAIL: True,
            NotificationChannel.SLACK: True,
            NotificationChannel.DISCORD: True,
            NotificationChannel.TEAMS: True,
            NotificationChannel.WEBHOOK: True
        }
        
        # Rate limiting settings
        self.rate_limits = {
            NotificationPriority.LOW: timedelta(hours=1),
            NotificationPriority.MEDIUM: timedelta(minutes=30),
            NotificationPriority.HIGH: timedelta(minutes=10),
            NotificationPriority.CRITICAL: timedelta(minutes=1)
        }
        
        # Track last notification times for rate limiting
        self.last_notifications = {}
        
        # Notification queue for batch processing
        self.notification_queue = []
        
        self.logger.info("Notification manager initialized")
    
    def configure_channels(self, channels: Dict[NotificationChannel, bool]) -> None:
        """Configure which notification channels are enabled"""
        self.enabled_channels.update(channels)
        self.logger.info(f"Updated notification channels: {channels}")
    
    def configure_rate_limits(self, limits: Dict[NotificationPriority, timedelta]) -> None:
        """Configure rate limits for different priority levels"""
        self.rate_limits.update(limits)
        self.logger.info(f"Updated rate limits: {limits}")
    
    def _should_send_notification(self, notification_type: str, 
                                 priority: NotificationPriority) -> bool:
        """Check if notification should be sent based on rate limiting"""
        if priority == NotificationPriority.CRITICAL:
            return True  # Always send critical notifications
        
        key = f"{notification_type}_{priority.value}"
        last_sent = self.last_notifications.get(key)
        
        if not last_sent:
            return True
        
        time_since_last = datetime.now() - last_sent
        rate_limit = self.rate_limits.get(priority, timedelta(minutes=30))
        
        return time_since_last >= rate_limit
    
    def _update_last_notification(self, notification_type: str, 
                                 priority: NotificationPriority) -> None:
        """Update last notification timestamp"""
        key = f"{notification_type}_{priority.value}"
        self.last_notifications[key] = datetime.now()
    
    def send_notification(self, 
                         notification_type: str,
                         message: str,
                         priority: NotificationPriority = NotificationPriority.MEDIUM,
                         channels: List[NotificationChannel] = None,
                         data: Dict[str, Any] = None,
                         recipients: List[str] = None) -> Dict[str, bool]:
        """Send notification through specified channels"""
        
        # Check rate limiting
        if not self._should_send_notification(notification_type, priority):
            self.logger.info(f"Notification {notification_type} rate limited")
            return {}
        
        # Default to all channels if none specified
        if channels is None:
            channels = [NotificationChannel.EMAIL, NotificationChannel.SLACK]
        
        # Filter enabled channels
        active_channels = [
            channel for channel in channels 
            if self.enabled_channels.get(channel, False)
        ]
        
        if not active_channels:
            self.logger.warning("No active notification channels configured")
            return {}
        
        results = {}
        data = data or {}
        
        # Send through each channel
        for channel in active_channels:
            try:
                if channel == NotificationChannel.EMAIL:
                    success = self._send_email_notification(
                        notification_type, message, priority, data, recipients
                    )
                    results['email'] = success
                    
                elif channel in [NotificationChannel.SLACK, NotificationChannel.DISCORD, 
                               NotificationChannel.TEAMS, NotificationChannel.WEBHOOK]:
                    success = self._send_webhook_notification(
                        channel, notification_type, message, priority, data
                    )
                    results[channel.value] = success
                    
            except Exception as e:
                self.logger.error(f"Failed to send notification via {channel.value}: {e}")
                results[channel.value] = False
        
        # Update rate limiting timestamp if any notification was sent
        if any(results.values()):
            self._update_last_notification(notification_type, priority)
        
        return results
    
    def _send_email_notification(self, notification_type: str, message: str,
                                priority: NotificationPriority, data: Dict[str, Any],
                                recipients: List[str] = None) -> bool:
        """Send email notification"""
        try:
            if notification_type == 'alert':
                return self.email_notifier.send_alert_email(
                    alert_type=data.get('alert_type', 'General Alert'),
                    message=message,
                    severity=priority.value,
                    details=data.get('details', {}),
                    recipients=recipients
                )
            elif notification_type == 'daily_report':
                return self.email_notifier.send_daily_report(
                    report_data=data,
                    recipients=recipients
                )
            elif notification_type == 'error':
                return self.email_notifier.send_error_notification(
                    error_type=data.get('error_type', 'System Error'),
                    error_message=message,
                    traceback=data.get('traceback', ''),
                    recipients=recipients
                )
            elif notification_type == 'profile_update':
                return self.email_notifier.send_profile_update_notification(
                    profile_data=data.get('profile_data', {}),
                    changes=data.get('changes', {}),
                    recipients=recipients
                )
            elif notification_type == 'system_status':
                return self.email_notifier.send_system_status_update(
                    status_data=data,
                    recipients=recipients
                )
            else:
                # Generic email
                return self.email_notifier.send_email(
                    subject=f"Gossip Stalker - {notification_type.title()}",
                    body=message,
                    recipients=recipients or ['admin@example.com']
                )
                
        except Exception as e:
            self.logger.error(f"Email notification failed: {e}")
            return False
    
    def _send_webhook_notification(self, channel: NotificationChannel,
                                  notification_type: str, message: str,
                                  priority: NotificationPriority,
                                  data: Dict[str, Any]) -> bool:
        """Send webhook notification"""
        try:
            if notification_type == 'alert':
                webhook_types = [channel.value] if channel != NotificationChannel.WEBHOOK else ['custom']
                results = self.webhook_notifier.send_alert_webhook(
                    alert_type=data.get('alert_type', 'General Alert'),
                    message=message,
                    severity=priority.value,
                    details=data.get('details', {}),
                    webhook_types=webhook_types
                )
                return any(results.values())
                
            elif notification_type == 'daily_report':
                webhook_types = [channel.value] if channel != NotificationChannel.WEBHOOK else ['custom']
                results = self.webhook_notifier.send_report_webhook(
                    report_data=data,
                    webhook_types=webhook_types
                )
                return any(results.values())
                
            else:
                # Generic webhook
                webhook_payload = {
                    'type': notification_type,
                    'message': message,
                    'priority': priority.value,
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                }
                
                return self.webhook_notifier.send_webhook(
                    webhook_type=channel.value,
                    payload=webhook_payload
                )
                
        except Exception as e:
            self.logger.error(f"Webhook notification failed for {channel.value}: {e}")
            return False
    
    def send_alert(self, alert_type: str, message: str,
                  severity: str = 'warning',
                  details: Dict[str, Any] = None,
                  channels: List[NotificationChannel] = None) -> Dict[str, bool]:
        """Send alert notification"""
        priority_map = {
            'info': NotificationPriority.LOW,
            'warning': NotificationPriority.MEDIUM,
            'error': NotificationPriority.HIGH,
            'critical': NotificationPriority.CRITICAL
        }
        
        priority = priority_map.get(severity, NotificationPriority.MEDIUM)
        
        return self.send_notification(
            notification_type='alert',
            message=message,
            priority=priority,
            channels=channels or [NotificationChannel.EMAIL, NotificationChannel.SLACK],
            data={
                'alert_type': alert_type,
                'severity': severity,
                'details': details or {}
            }
        )
    
    def send_daily_report(self, report_data: Dict[str, Any],
                         channels: List[NotificationChannel] = None) -> Dict[str, bool]:
        """Send daily report notification"""
        report_date = report_data.get('date', datetime.now().date())
        total_events = report_data.get('total_events', 0)
        
        message = f"Daily report for {report_date}: {total_events} events processed"
        
        return self.send_notification(
            notification_type='daily_report',
            message=message,
            priority=NotificationPriority.LOW,
            channels=channels or [NotificationChannel.EMAIL],
            data=report_data
        )
    
    def send_error_notification(self, error_type: str, error_message: str,
                               traceback: str = '',
                               channels: List[NotificationChannel] = None) -> Dict[str, bool]:
        """Send error notification"""
        return self.send_notification(
            notification_type='error',
            message=error_message,
            priority=NotificationPriority.HIGH,
            channels=channels or [NotificationChannel.EMAIL, NotificationChannel.SLACK],
            data={
                'error_type': error_type,
                'traceback': traceback
            }
        )
    
    def send_profile_update(self, profile_data: Dict[str, Any],
                           changes: Dict[str, Any],
                           channels: List[NotificationChannel] = None) -> Dict[str, bool]:
        """Send profile update notification"""
        username = profile_data.get('username', 'Unknown')
        change_count = len(changes)
        
        message = f"Profile {username} updated with {change_count} changes"
        
        return self.send_notification(
            notification_type='profile_update',
            message=message,
            priority=NotificationPriority.LOW,
            channels=channels or [NotificationChannel.EMAIL],
            data={
                'profile_data': profile_data,
                'changes': changes
            }
        )
    
    def send_system_status(self, status_data: Dict[str, Any],
                          channels: List[NotificationChannel] = None) -> Dict[str, bool]:
        """Send system status notification"""
        overall_status = status_data.get('overall_status', 'unknown')
        message = f"System status update: {overall_status}"
        
        priority = NotificationPriority.HIGH if overall_status == 'error' else NotificationPriority.LOW
        
        return self.send_notification(
            notification_type='system_status',
            message=message,
            priority=priority,
            channels=channels or [NotificationChannel.EMAIL],
            data=status_data
        )
    
    async def send_notification_async(self, 
                                     notification_type: str,
                                     message: str,
                                     priority: NotificationPriority = NotificationPriority.MEDIUM,
                                     channels: List[NotificationChannel] = None,
                                     data: Dict[str, Any] = None,
                                     recipients: List[str] = None) -> Dict[str, bool]:
        """Send notification asynchronously"""
        
        # Check rate limiting
        if not self._should_send_notification(notification_type, priority):
            self.logger.info(f"Notification {notification_type} rate limited")
            return {}
        
        # Default to all channels if none specified
        if channels is None:
            channels = [NotificationChannel.EMAIL, NotificationChannel.SLACK]
        
        # Filter enabled channels
        active_channels = [
            channel for channel in channels 
            if self.enabled_channels.get(channel, False)
        ]
        
        if not active_channels:
            self.logger.warning("No active notification channels configured")
            return {}
        
        results = {}
        data = data or {}
        
        # Create tasks for async execution
        tasks = []
        
        for channel in active_channels:
            if channel == NotificationChannel.EMAIL:
                # Email is synchronous, run in executor
                task = asyncio.create_task(
                    asyncio.get_event_loop().run_in_executor(
                        None,
                        self._send_email_notification,
                        notification_type, message, priority, data, recipients
                    )
                )
                tasks.append((channel.value, task))
                
            elif channel in [NotificationChannel.SLACK, NotificationChannel.DISCORD, 
                           NotificationChannel.TEAMS, NotificationChannel.WEBHOOK]:
                # Webhooks can be async
                task = asyncio.create_task(
                    self._send_webhook_notification_async(
                        channel, notification_type, message, priority, data
                    )
                )
                tasks.append((channel.value, task))
        
        # Wait for all tasks to complete
        for channel_name, task in tasks:
            try:
                result = await task
                results[channel_name] = result
            except Exception as e:
                self.logger.error(f"Async notification failed for {channel_name}: {e}")
                results[channel_name] = False
        
        # Update rate limiting timestamp if any notification was sent
        if any(results.values()):
            self._update_last_notification(notification_type, priority)
        
        return results
    
    async def _send_webhook_notification_async(self, channel: NotificationChannel,
                                              notification_type: str, message: str,
                                              priority: NotificationPriority,
                                              data: Dict[str, Any]) -> bool:
        """Send webhook notification asynchronously"""
        try:
            if notification_type == 'alert':
                webhook_types = [channel.value] if channel != NotificationChannel.WEBHOOK else ['custom']
                results = await self.webhook_notifier._send_webhook_async(
                    webhook_type=webhook_types[0],
                    payload={
                        'alert_type': data.get('alert_type', 'General Alert'),
                        'message': message,
                        'severity': priority.value,
                        'details': data.get('details', {}),
                        'timestamp': datetime.now().isoformat(),
                        'source': 'Gossip Stalker'
                    }
                )
                return results
                
            else:
                # Generic webhook
                webhook_payload = {
                    'type': notification_type,
                    'message': message,
                    'priority': priority.value,
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                }
                
                return await self.webhook_notifier._send_webhook_async(
                    webhook_type=channel.value,
                    payload=webhook_payload
                )
                
        except Exception as e:
            self.logger.error(f"Async webhook notification failed for {channel.value}: {e}")
            return False
    
    def add_to_queue(self, notification_type: str, message: str,
                    priority: NotificationPriority = NotificationPriority.MEDIUM,
                    channels: List[NotificationChannel] = None,
                    data: Dict[str, Any] = None,
                    recipients: List[str] = None) -> None:
        """Add notification to queue for batch processing"""
        notification = {
            'type': notification_type,
            'message': message,
            'priority': priority,
            'channels': channels,
            'data': data,
            'recipients': recipients,
            'timestamp': datetime.now()
        }
        
        self.notification_queue.append(notification)
        self.logger.debug(f"Added notification to queue: {notification_type}")
    
    async def process_queue(self, batch_size: int = 10) -> Dict[str, int]:
        """Process notification queue in batches"""
        if not self.notification_queue:
            return {'processed': 0, 'failed': 0}
        
        processed = 0
        failed = 0
        
        # Process in batches
        while self.notification_queue and processed < batch_size:
            notification = self.notification_queue.pop(0)
            
            try:
                results = await self.send_notification_async(
                    notification_type=notification['type'],
                    message=notification['message'],
                    priority=notification['priority'],
                    channels=notification['channels'],
                    data=notification['data'],
                    recipients=notification['recipients']
                )
                
                if any(results.values()):
                    processed += 1
                else:
                    failed += 1
                    
            except Exception as e:
                self.logger.error(f"Failed to process queued notification: {e}")
                failed += 1
        
        self.logger.info(f"Processed {processed} notifications, {failed} failed")
        return {'processed': processed, 'failed': failed}
    
    def get_queue_size(self) -> int:
        """Get current queue size"""
        return len(self.notification_queue)
    
    def clear_queue(self) -> int:
        """Clear notification queue"""
        size = len(self.notification_queue)
        self.notification_queue.clear()
        self.logger.info(f"Cleared {size} notifications from queue")
        return size
    
    def get_notification_stats(self) -> Dict[str, Any]:
        """Get notification statistics"""
        return {
            'enabled_channels': {k.value: v for k, v in self.enabled_channels.items()},
            'rate_limits': {k.value: v.total_seconds() for k, v in self.rate_limits.items()},
            'last_notifications': self.last_notifications,
            'queue_size': len(self.notification_queue),
            'email_configured': self.email_notifier.is_configured(),
            'webhook_status': self.webhook_notifier.get_webhook_status()
        }
    
    def test_all_channels(self) -> Dict[str, bool]:
        """Test all configured notification channels"""
        results = {}
        
        # Test email
        if self.enabled_channels.get(NotificationChannel.EMAIL):
            try:
                results['email'] = self.email_notifier.send_email(
                    subject="Gossip Stalker - Test Email",
                    body="This is a test email from Gossip Stalker notification system.",
                    recipients=['admin@example.com']
                )
            except Exception as e:
                self.logger.error(f"Email test failed: {e}")
                results['email'] = False
        
        # Test webhooks
        webhook_channels = [NotificationChannel.SLACK, NotificationChannel.DISCORD, 
                          NotificationChannel.TEAMS, NotificationChannel.WEBHOOK]
        
        for channel in webhook_channels:
            if self.enabled_channels.get(channel):
                try:
                    results[channel.value] = self.webhook_notifier.test_webhook(channel.value)
                except Exception as e:
                    self.logger.error(f"Webhook test failed for {channel.value}: {e}")
                    results[channel.value] = False
        
        return results