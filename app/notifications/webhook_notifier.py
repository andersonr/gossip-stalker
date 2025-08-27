"""Webhook notification system for Gossip Stalker application"""

import json
import hmac
import hashlib
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import httpx
from urllib.parse import urlparse

from ..utils.logger import GossipStalkerLogger
from ..utils.exceptions import NotificationException
from ..utils.config import ConfigManager


class WebhookNotifier:
    """Webhook notification service"""
    
    def __init__(self, default_timeout: int = 30, max_retries: int = 3):
        self.logger = GossipStalkerLogger().get_logger('webhook_notifier')
        self.config = ConfigManager().load_config()
        self.default_timeout = default_timeout
        self.max_retries = max_retries
        
        # Webhook configurations
        self.webhooks = {
            'slack': {
                'url': '',
                'secret': '',
                'enabled': False
            },
            'discord': {
                'url': '',
                'secret': '',
                'enabled': False
            },
            'teams': {
                'url': '',
                'secret': '',
                'enabled': False
            },
            'custom': {
                'url': '',
                'secret': '',
                'enabled': False
            }
        }
        
        self.logger.info("Webhook notifier initialized")
    
    def configure_webhook(self, webhook_type: str, url: str, 
                         secret: str = None, enabled: bool = True) -> None:
        """Configure webhook"""
        if webhook_type not in self.webhooks:
            raise NotificationException(f"Unknown webhook type: {webhook_type}")
        
        # Validate URL
        parsed_url = urlparse(url)
        if not parsed_url.scheme or not parsed_url.netloc:
            raise NotificationException(f"Invalid webhook URL: {url}")
        
        self.webhooks[webhook_type] = {
            'url': url,
            'secret': secret or '',
            'enabled': enabled
        }
        
        self.logger.info(f"Configured {webhook_type} webhook: {url}")
    
    def _generate_signature(self, payload: str, secret: str) -> str:
        """Generate HMAC signature for webhook payload"""
        if not secret:
            return ''
        
        signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"
    
    def _create_headers(self, webhook_type: str, payload: str, 
                       custom_headers: Dict[str, str] = None) -> Dict[str, str]:
        """Create headers for webhook request"""
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'Gossip-Stalker-Webhook/1.0'
        }
        
        # Add custom headers
        if custom_headers:
            headers.update(custom_headers)
        
        # Add signature if secret is configured
        webhook_config = self.webhooks.get(webhook_type, {})
        secret = webhook_config.get('secret')
        
        if secret:
            signature = self._generate_signature(payload, secret)
            
            if webhook_type == 'slack':
                headers['X-Slack-Signature'] = signature
            elif webhook_type == 'discord':
                headers['X-Signature-Ed25519'] = signature
            elif webhook_type == 'teams':
                headers['Authorization'] = f"Bearer {secret}"
            else:
                headers['X-Hub-Signature-256'] = signature
        
        return headers
    
    async def _send_webhook_async(self, webhook_type: str, payload: Dict[str, Any],
                                 custom_headers: Dict[str, str] = None,
                                 timeout: int = None) -> bool:
        """Send webhook asynchronously"""
        webhook_config = self.webhooks.get(webhook_type)
        
        if not webhook_config or not webhook_config.get('enabled'):
            self.logger.warning(f"Webhook {webhook_type} is not configured or disabled")
            return False
        
        url = webhook_config.get('url')
        if not url:
            self.logger.error(f"No URL configured for webhook {webhook_type}")
            return False
        
        payload_str = json.dumps(payload, default=str)
        headers = self._create_headers(webhook_type, payload_str, custom_headers)
        timeout = timeout or self.default_timeout
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        url,
                        content=payload_str,
                        headers=headers,
                        timeout=timeout
                    )
                    
                    if response.status_code in [200, 201, 202, 204]:
                        self.logger.info(f"Webhook {webhook_type} sent successfully")
                        return True
                    else:
                        self.logger.warning(
                            f"Webhook {webhook_type} returned status {response.status_code}: {response.text}"
                        )
                        
            except Exception as e:
                self.logger.error(f"Webhook {webhook_type} attempt {attempt + 1} failed: {e}")
                
                if attempt == self.max_retries - 1:
                    raise NotificationException(f"Webhook {webhook_type} failed after {self.max_retries} attempts: {e}")
        
        return False
    
    def send_webhook(self, webhook_type: str, payload: Dict[str, Any],
                    custom_headers: Dict[str, str] = None,
                    timeout: int = None) -> bool:
        """Send webhook synchronously"""
        webhook_config = self.webhooks.get(webhook_type)
        
        if not webhook_config or not webhook_config.get('enabled'):
            self.logger.warning(f"Webhook {webhook_type} is not configured or disabled")
            return False
        
        url = webhook_config.get('url')
        if not url:
            self.logger.error(f"No URL configured for webhook {webhook_type}")
            return False
        
        payload_str = json.dumps(payload, default=str)
        headers = self._create_headers(webhook_type, payload_str, custom_headers)
        timeout = timeout or self.default_timeout
        
        for attempt in range(self.max_retries):
            try:
                with httpx.Client() as client:
                    response = client.post(
                        url,
                        content=payload_str,
                        headers=headers,
                        timeout=timeout
                    )
                    
                    if response.status_code in [200, 201, 202, 204]:
                        self.logger.info(f"Webhook {webhook_type} sent successfully")
                        return True
                    else:
                        self.logger.warning(
                            f"Webhook {webhook_type} returned status {response.status_code}: {response.text}"
                        )
                        
            except Exception as e:
                self.logger.error(f"Webhook {webhook_type} attempt {attempt + 1} failed: {e}")
                
                if attempt == self.max_retries - 1:
                    raise NotificationException(f"Webhook {webhook_type} failed after {self.max_retries} attempts: {e}")
        
        return False
    
    def send_slack_notification(self, message: str, channel: str = None,
                               username: str = None, icon_emoji: str = None,
                               attachments: List[Dict[str, Any]] = None) -> bool:
        """Send Slack notification"""
        payload = {
            'text': message,
            'timestamp': datetime.now().isoformat()
        }
        
        if channel:
            payload['channel'] = channel
        if username:
            payload['username'] = username
        if icon_emoji:
            payload['icon_emoji'] = icon_emoji
        if attachments:
            payload['attachments'] = attachments
        
        return self.send_webhook('slack', payload)
    
    def send_discord_notification(self, message: str, username: str = None,
                                 avatar_url: str = None,
                                 embeds: List[Dict[str, Any]] = None) -> bool:
        """Send Discord notification"""
        payload = {
            'content': message,
            'timestamp': datetime.now().isoformat()
        }
        
        if username:
            payload['username'] = username
        if avatar_url:
            payload['avatar_url'] = avatar_url
        if embeds:
            payload['embeds'] = embeds
        
        return self.send_webhook('discord', payload)
    
    def send_teams_notification(self, title: str, message: str,
                               color: str = None,
                               sections: List[Dict[str, Any]] = None) -> bool:
        """Send Microsoft Teams notification"""
        payload = {
            '@type': 'MessageCard',
            '@context': 'http://schema.org/extensions',
            'title': title,
            'text': message,
            'timestamp': datetime.now().isoformat()
        }
        
        if color:
            payload['themeColor'] = color
        if sections:
            payload['sections'] = sections
        
        return self.send_webhook('teams', payload)
    
    def send_alert_webhook(self, alert_type: str, message: str,
                          severity: str = 'warning',
                          details: Dict[str, Any] = None,
                          webhook_types: List[str] = None) -> Dict[str, bool]:
        """Send alert to multiple webhooks"""
        if webhook_types is None:
            webhook_types = ['slack', 'discord', 'teams', 'custom']
        
        # Create alert payload
        alert_payload = {
            'alert_type': alert_type,
            'message': message,
            'severity': severity,
            'details': details or {},
            'timestamp': datetime.now().isoformat(),
            'source': 'Gossip Stalker'
        }
        
        results = {}
        
        for webhook_type in webhook_types:
            try:
                if webhook_type == 'slack':
                    color = {
                        'critical': 'danger',
                        'error': 'danger',
                        'warning': 'warning',
                        'info': 'good'
                    }.get(severity, 'warning')
                    
                    attachments = [{
                        'color': color,
                        'title': f"Alert: {alert_type}",
                        'text': message,
                        'fields': [
                            {'title': 'Severity', 'value': severity, 'short': True},
                            {'title': 'Source', 'value': 'Gossip Stalker', 'short': True}
                        ],
                        'ts': int(datetime.now().timestamp())
                    }]
                    
                    results[webhook_type] = self.send_slack_notification(
                        message=f"🚨 {alert_type}",
                        attachments=attachments
                    )
                    
                elif webhook_type == 'discord':
                    color_map = {
                        'critical': 0xFF0000,  # Red
                        'error': 0xFF0000,     # Red
                        'warning': 0xFFA500,   # Orange
                        'info': 0x00FF00       # Green
                    }
                    
                    embeds = [{
                        'title': f"🚨 Alert: {alert_type}",
                        'description': message,
                        'color': color_map.get(severity, 0xFFA500),
                        'fields': [
                            {'name': 'Severity', 'value': severity, 'inline': True},
                            {'name': 'Source', 'value': 'Gossip Stalker', 'inline': True}
                        ],
                        'timestamp': datetime.now().isoformat()
                    }]
                    
                    results[webhook_type] = self.send_discord_notification(
                        message=f"🚨 {alert_type}",
                        embeds=embeds
                    )
                    
                elif webhook_type == 'teams':
                    color_map = {
                        'critical': 'FF0000',
                        'error': 'FF0000',
                        'warning': 'FFA500',
                        'info': '00FF00'
                    }
                    
                    sections = [{
                        'activityTitle': f"Alert: {alert_type}",
                        'activitySubtitle': f"Severity: {severity}",
                        'activityText': message,
                        'facts': [
                            {'name': 'Source', 'value': 'Gossip Stalker'},
                            {'name': 'Timestamp', 'value': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                        ]
                    }]
                    
                    results[webhook_type] = self.send_teams_notification(
                        title=f"🚨 Gossip Stalker Alert",
                        message=message,
                        color=color_map.get(severity, 'FFA500'),
                        sections=sections
                    )
                    
                else:
                    # Custom webhook - send raw alert payload
                    results[webhook_type] = self.send_webhook(webhook_type, alert_payload)
                    
            except Exception as e:
                self.logger.error(f"Failed to send alert to {webhook_type}: {e}")
                results[webhook_type] = False
        
        return results
    
    def send_report_webhook(self, report_data: Dict[str, Any],
                           webhook_types: List[str] = None) -> Dict[str, bool]:
        """Send daily report to webhooks"""
        if webhook_types is None:
            webhook_types = ['slack', 'discord', 'teams']
        
        report_date = report_data.get('date', datetime.now().date())
        total_events = report_data.get('total_events', 0)
        total_follows = report_data.get('total_follows', 0)
        total_unfollows = report_data.get('total_unfollows', 0)
        
        results = {}
        
        for webhook_type in webhook_types:
            try:
                if webhook_type == 'slack':
                    attachments = [{
                        'color': 'good',
                        'title': f"📊 Daily Report - {report_date}",
                        'fields': [
                            {'title': 'Total Events', 'value': str(total_events), 'short': True},
                            {'title': 'Follows', 'value': str(total_follows), 'short': True},
                            {'title': 'Unfollows', 'value': str(total_unfollows), 'short': True}
                        ],
                        'ts': int(datetime.now().timestamp())
                    }]
                    
                    results[webhook_type] = self.send_slack_notification(
                        message=f"📊 Daily Report for {report_date}",
                        attachments=attachments
                    )
                    
                elif webhook_type == 'discord':
                    embeds = [{
                        'title': f"📊 Daily Report - {report_date}",
                        'color': 0x00FF00,
                        'fields': [
                            {'name': 'Total Events', 'value': str(total_events), 'inline': True},
                            {'name': 'Follows', 'value': str(total_follows), 'inline': True},
                            {'name': 'Unfollows', 'value': str(total_unfollows), 'inline': True}
                        ],
                        'timestamp': datetime.now().isoformat()
                    }]
                    
                    results[webhook_type] = self.send_discord_notification(
                        message=f"📊 Daily Report for {report_date}",
                        embeds=embeds
                    )
                    
                elif webhook_type == 'teams':
                    sections = [{
                        'activityTitle': f"Daily Report - {report_date}",
                        'activitySubtitle': 'Gossip Stalker Analytics',
                        'facts': [
                            {'name': 'Total Events', 'value': str(total_events)},
                            {'name': 'Follows', 'value': str(total_follows)},
                            {'name': 'Unfollows', 'value': str(total_unfollows)}
                        ]
                    }]
                    
                    results[webhook_type] = self.send_teams_notification(
                        title="📊 Gossip Stalker Daily Report",
                        message=f"Daily analytics report for {report_date}",
                        color='00FF00',
                        sections=sections
                    )
                    
            except Exception as e:
                self.logger.error(f"Failed to send report to {webhook_type}: {e}")
                results[webhook_type] = False
        
        return results
    
    def test_webhook(self, webhook_type: str) -> bool:
        """Test webhook connection"""
        test_payload = {
            'message': 'This is a test message from Gossip Stalker',
            'timestamp': datetime.now().isoformat(),
            'test': True
        }
        
        try:
            return self.send_webhook(webhook_type, test_payload)
        except Exception as e:
            self.logger.error(f"Webhook test failed for {webhook_type}: {e}")
            return False
    
    def get_webhook_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all configured webhooks"""
        status = {}
        
        for webhook_type, config in self.webhooks.items():
            status[webhook_type] = {
                'configured': bool(config.get('url')),
                'enabled': config.get('enabled', False),
                'url': config.get('url', ''),
                'has_secret': bool(config.get('secret'))
            }
        
        return status