"""Alert system for monitoring application health and performance"""

import asyncio
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
import psutil
import threading
import time

from .notification_manager import NotificationManager, NotificationPriority, NotificationChannel
from ..utils.logger import GossipStalkerLogger
from ..utils.exceptions import AlertSystemException
from ..utils.config import ConfigManager
from ..database.models import Profile, Event
from ..database.connection import get_db_session


class AlertType(Enum):
    """Types of alerts"""
    SYSTEM_HEALTH = "system_health"
    DATABASE_ERROR = "database_error"
    INSTAGRAM_API_ERROR = "instagram_api_error"
    CELERY_WORKER_DOWN = "celery_worker_down"
    HIGH_MEMORY_USAGE = "high_memory_usage"
    HIGH_CPU_USAGE = "high_cpu_usage"
    DISK_SPACE_LOW = "disk_space_low"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    DATA_COLLECTION_FAILED = "data_collection_failed"
    PROFILE_SYNC_ERROR = "profile_sync_error"
    REPORT_GENERATION_FAILED = "report_generation_failed"
    CUSTOM = "custom"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertRule:
    """Alert rule definition"""
    
    def __init__(self, 
                 alert_type: AlertType,
                 name: str,
                 condition: Callable[[], bool],
                 severity: AlertSeverity = AlertSeverity.WARNING,
                 message_template: str = "",
                 cooldown: timedelta = timedelta(minutes=30),
                 enabled: bool = True,
                 channels: List[NotificationChannel] = None):
        self.alert_type = alert_type
        self.name = name
        self.condition = condition
        self.severity = severity
        self.message_template = message_template
        self.cooldown = cooldown
        self.enabled = enabled
        self.channels = channels or [NotificationChannel.EMAIL, NotificationChannel.SLACK]
        self.last_triggered = None
        self.trigger_count = 0


class AlertSystem:
    """Comprehensive alert monitoring system"""
    
    def __init__(self):
        self.logger = GossipStalkerLogger().get_logger('alert_system')
        self.config = ConfigManager().load_config()
        self.notification_manager = NotificationManager()
        
        # Alert rules registry
        self.alert_rules: Dict[str, AlertRule] = {}
        
        # System monitoring settings
        self.monitoring_interval = 60  # seconds
        self.monitoring_active = False
        self.monitoring_thread = None
        
        # Thresholds
        self.thresholds = {
            'cpu_usage': 80.0,  # percentage
            'memory_usage': 85.0,  # percentage
            'disk_usage': 90.0,  # percentage
            'database_response_time': 5.0,  # seconds
            'api_error_rate': 10.0,  # percentage
            'failed_tasks_rate': 15.0  # percentage
        }
        
        # Alert history
        self.alert_history = []
        self.max_history_size = 1000
        
        # Initialize default alert rules
        self._setup_default_rules()
        
        self.logger.info("Alert system initialized")
    
    def _setup_default_rules(self) -> None:
        """Setup default alert rules"""
        
        # System health rules
        self.add_rule(AlertRule(
            alert_type=AlertType.HIGH_CPU_USAGE,
            name="High CPU Usage",
            condition=lambda: psutil.cpu_percent(interval=1) > self.thresholds['cpu_usage'],
            severity=AlertSeverity.WARNING,
            message_template="CPU usage is {cpu_usage:.1f}%, exceeding threshold of {threshold}%",
            cooldown=timedelta(minutes=15)
        ))
        
        self.add_rule(AlertRule(
            alert_type=AlertType.HIGH_MEMORY_USAGE,
            name="High Memory Usage",
            condition=lambda: psutil.virtual_memory().percent > self.thresholds['memory_usage'],
            severity=AlertSeverity.WARNING,
            message_template="Memory usage is {memory_usage:.1f}%, exceeding threshold of {threshold}%",
            cooldown=timedelta(minutes=15)
        ))
        
        self.add_rule(AlertRule(
            alert_type=AlertType.DISK_SPACE_LOW,
            name="Low Disk Space",
            condition=lambda: psutil.disk_usage('/').percent > self.thresholds['disk_usage'],
            severity=AlertSeverity.ERROR,
            message_template="Disk usage is {disk_usage:.1f}%, exceeding threshold of {threshold}%",
            cooldown=timedelta(hours=1)
        ))
        
        # Database health rule
        self.add_rule(AlertRule(
            alert_type=AlertType.DATABASE_ERROR,
            name="Database Connection Issues",
            condition=self._check_database_health,
            severity=AlertSeverity.CRITICAL,
            message_template="Database connection or query performance issues detected",
            cooldown=timedelta(minutes=5)
        ))
        
        # Celery worker rule
        self.add_rule(AlertRule(
            alert_type=AlertType.CELERY_WORKER_DOWN,
            name="Celery Worker Down",
            condition=self._check_celery_workers,
            severity=AlertSeverity.CRITICAL,
            message_template="One or more Celery workers are not responding",
            cooldown=timedelta(minutes=10)
        ))
    
    def add_rule(self, rule: AlertRule) -> None:
        """Add alert rule"""
        self.alert_rules[rule.name] = rule
        self.logger.info(f"Added alert rule: {rule.name}")
    
    def remove_rule(self, rule_name: str) -> bool:
        """Remove alert rule"""
        if rule_name in self.alert_rules:
            del self.alert_rules[rule_name]
            self.logger.info(f"Removed alert rule: {rule_name}")
            return True
        return False
    
    def enable_rule(self, rule_name: str) -> bool:
        """Enable alert rule"""
        if rule_name in self.alert_rules:
            self.alert_rules[rule_name].enabled = True
            self.logger.info(f"Enabled alert rule: {rule_name}")
            return True
        return False
    
    def disable_rule(self, rule_name: str) -> bool:
        """Disable alert rule"""
        if rule_name in self.alert_rules:
            self.alert_rules[rule_name].enabled = False
            self.logger.info(f"Disabled alert rule: {rule_name}")
            return True
        return False
    
    def update_threshold(self, threshold_name: str, value: float) -> None:
        """Update monitoring threshold"""
        if threshold_name in self.thresholds:
            old_value = self.thresholds[threshold_name]
            self.thresholds[threshold_name] = value
            self.logger.info(f"Updated threshold {threshold_name}: {old_value} -> {value}")
        else:
            raise AlertSystemException(f"Unknown threshold: {threshold_name}")
    
    def _check_database_health(self) -> bool:
        """Check database health"""
        try:
            start_time = time.time()
            
            with get_db_session() as session:
                # Simple query to test connection
                session.execute("SELECT 1")
                
            response_time = time.time() - start_time
            
            # Check if response time exceeds threshold
            return response_time > self.thresholds['database_response_time']
            
        except Exception as e:
            self.logger.error(f"Database health check failed: {e}")
            return True  # Trigger alert on error
    
    def _check_celery_workers(self) -> bool:
        """Check Celery worker status"""
        try:
            from celery import current_app
            
            # Get active workers
            inspect = current_app.control.inspect()
            active_workers = inspect.active()
            
            if not active_workers:
                return True  # No workers found
            
            # Check if workers are responding
            stats = inspect.stats()
            if not stats:
                return True  # Workers not responding
            
            return False  # Workers are healthy
            
        except Exception as e:
            self.logger.error(f"Celery worker check failed: {e}")
            return True  # Trigger alert on error
    
    def _should_trigger_alert(self, rule: AlertRule) -> bool:
        """Check if alert should be triggered based on cooldown"""
        if not rule.enabled:
            return False
        
        if rule.last_triggered is None:
            return True
        
        time_since_last = datetime.now() - rule.last_triggered
        return time_since_last >= rule.cooldown
    
    def _format_alert_message(self, rule: AlertRule, context: Dict[str, Any] = None) -> str:
        """Format alert message with context data"""
        if not rule.message_template:
            return f"Alert triggered: {rule.name}"
        
        try:
            # Get system metrics for context
            system_context = {
                'cpu_usage': psutil.cpu_percent(),
                'memory_usage': psutil.virtual_memory().percent,
                'disk_usage': psutil.disk_usage('/').percent,
                'threshold': self.thresholds.get(rule.alert_type.value.replace('high_', '').replace('_low', ''), 0)
            }
            
            if context:
                system_context.update(context)
            
            return rule.message_template.format(**system_context)
            
        except Exception as e:
            self.logger.error(f"Failed to format alert message: {e}")
            return f"Alert triggered: {rule.name}"
    
    def trigger_alert(self, rule_name: str, context: Dict[str, Any] = None,
                     override_cooldown: bool = False) -> bool:
        """Manually trigger an alert"""
        if rule_name not in self.alert_rules:
            raise AlertSystemException(f"Alert rule not found: {rule_name}")
        
        rule = self.alert_rules[rule_name]
        
        if not override_cooldown and not self._should_trigger_alert(rule):
            self.logger.debug(f"Alert {rule_name} is in cooldown period")
            return False
        
        # Format alert message
        message = self._format_alert_message(rule, context)
        
        # Send notification
        try:
            results = self.notification_manager.send_alert(
                alert_type=rule.alert_type.value,
                message=message,
                severity=rule.severity.value,
                details=context or {},
                channels=rule.channels
            )
            
            # Update rule state
            rule.last_triggered = datetime.now()
            rule.trigger_count += 1
            
            # Add to history
            alert_record = {
                'rule_name': rule_name,
                'alert_type': rule.alert_type.value,
                'severity': rule.severity.value,
                'message': message,
                'context': context or {},
                'timestamp': datetime.now(),
                'notification_results': results
            }
            
            self.alert_history.append(alert_record)
            
            # Trim history if needed
            if len(self.alert_history) > self.max_history_size:
                self.alert_history = self.alert_history[-self.max_history_size:]
            
            success = any(results.values()) if results else False
            
            if success:
                self.logger.info(f"Alert triggered successfully: {rule_name}")
            else:
                self.logger.warning(f"Alert triggered but notifications failed: {rule_name}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to trigger alert {rule_name}: {e}")
            return False
    
    def check_all_rules(self) -> Dict[str, bool]:
        """Check all alert rules and trigger if conditions are met"""
        results = {}
        
        for rule_name, rule in self.alert_rules.items():
            try:
                if not rule.enabled:
                    continue
                
                # Check if rule should be evaluated (cooldown)
                if not self._should_trigger_alert(rule):
                    continue
                
                # Evaluate condition
                if rule.condition():
                    results[rule_name] = self.trigger_alert(rule_name)
                else:
                    results[rule_name] = False
                    
            except Exception as e:
                self.logger.error(f"Error checking rule {rule_name}: {e}")
                results[rule_name] = False
        
        return results
    
    def start_monitoring(self) -> None:
        """Start continuous monitoring"""
        if self.monitoring_active:
            self.logger.warning("Monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        self.logger.info(f"Started alert monitoring with {self.monitoring_interval}s interval")
    
    def stop_monitoring(self) -> None:
        """Stop continuous monitoring"""
        if not self.monitoring_active:
            self.logger.warning("Monitoring is not active")
            return
        
        self.monitoring_active = False
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)
        
        self.logger.info("Stopped alert monitoring")
    
    def _monitoring_loop(self) -> None:
        """Main monitoring loop"""
        self.logger.info("Alert monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Check all rules
                results = self.check_all_rules()
                
                # Log summary if any alerts were triggered
                triggered_alerts = [name for name, triggered in results.items() if triggered]
                if triggered_alerts:
                    self.logger.info(f"Triggered alerts: {', '.join(triggered_alerts)}")
                
                # Sleep until next check
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.monitoring_interval)
        
        self.logger.info("Alert monitoring loop stopped")
    
    def send_custom_alert(self, alert_type: str, message: str,
                         severity: AlertSeverity = AlertSeverity.WARNING,
                         details: Dict[str, Any] = None,
                         channels: List[NotificationChannel] = None) -> bool:
        """Send custom alert"""
        try:
            results = self.notification_manager.send_alert(
                alert_type=alert_type,
                message=message,
                severity=severity.value,
                details=details or {},
                channels=channels or [NotificationChannel.EMAIL, NotificationChannel.SLACK]
            )
            
            # Add to history
            alert_record = {
                'rule_name': 'custom',
                'alert_type': alert_type,
                'severity': severity.value,
                'message': message,
                'context': details or {},
                'timestamp': datetime.now(),
                'notification_results': results
            }
            
            self.alert_history.append(alert_record)
            
            # Trim history if needed
            if len(self.alert_history) > self.max_history_size:
                self.alert_history = self.alert_history[-self.max_history_size:]
            
            success = any(results.values()) if results else False
            
            if success:
                self.logger.info(f"Custom alert sent successfully: {alert_type}")
            else:
                self.logger.warning(f"Custom alert sent but notifications failed: {alert_type}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to send custom alert: {e}")
            return False
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health status"""
        health_data = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'healthy',
            'components': {}
        }
        
        try:
            # System metrics
            cpu_usage = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            health_data['components']['system'] = {
                'status': 'healthy',
                'cpu_usage': cpu_usage,
                'memory_usage': memory.percent,
                'disk_usage': disk.percent,
                'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
            }
            
            # Check thresholds
            if cpu_usage > self.thresholds['cpu_usage']:
                health_data['components']['system']['status'] = 'warning'
                health_data['overall_status'] = 'warning'
            
            if memory.percent > self.thresholds['memory_usage']:
                health_data['components']['system']['status'] = 'warning'
                health_data['overall_status'] = 'warning'
            
            if disk.percent > self.thresholds['disk_usage']:
                health_data['components']['system']['status'] = 'error'
                health_data['overall_status'] = 'error'
            
        except Exception as e:
            self.logger.error(f"Failed to get system metrics: {e}")
            health_data['components']['system'] = {'status': 'error', 'error': str(e)}
            health_data['overall_status'] = 'error'
        
        try:
            # Database health
            start_time = time.time()
            with get_db_session() as session:
                session.execute("SELECT 1")
            db_response_time = time.time() - start_time
            
            db_status = 'healthy'
            if db_response_time > self.thresholds['database_response_time']:
                db_status = 'warning'
                if health_data['overall_status'] == 'healthy':
                    health_data['overall_status'] = 'warning'
            
            health_data['components']['database'] = {
                'status': db_status,
                'response_time': db_response_time
            }
            
        except Exception as e:
            self.logger.error(f"Database health check failed: {e}")
            health_data['components']['database'] = {'status': 'error', 'error': str(e)}
            health_data['overall_status'] = 'error'
        
        try:
            # Celery workers
            from celery import current_app
            inspect = current_app.control.inspect()
            active_workers = inspect.active()
            stats = inspect.stats()
            
            worker_status = 'healthy'
            if not active_workers or not stats:
                worker_status = 'error'
                health_data['overall_status'] = 'error'
            
            health_data['components']['celery'] = {
                'status': worker_status,
                'active_workers': len(active_workers) if active_workers else 0,
                'worker_stats': stats
            }
            
        except Exception as e:
            self.logger.error(f"Celery health check failed: {e}")
            health_data['components']['celery'] = {'status': 'error', 'error': str(e)}
            if health_data['overall_status'] == 'healthy':
                health_data['overall_status'] = 'warning'
        
        return health_data
    
    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert system statistics"""
        now = datetime.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        
        # Filter alerts by time period
        alerts_24h = [a for a in self.alert_history if a['timestamp'] >= last_24h]
        alerts_7d = [a for a in self.alert_history if a['timestamp'] >= last_7d]
        
        # Count by severity
        severity_counts_24h = {}
        severity_counts_7d = {}
        
        for alert in alerts_24h:
            severity = alert['severity']
            severity_counts_24h[severity] = severity_counts_24h.get(severity, 0) + 1
        
        for alert in alerts_7d:
            severity = alert['severity']
            severity_counts_7d[severity] = severity_counts_7d.get(severity, 0) + 1
        
        # Count by type
        type_counts_24h = {}
        type_counts_7d = {}
        
        for alert in alerts_24h:
            alert_type = alert['alert_type']
            type_counts_24h[alert_type] = type_counts_24h.get(alert_type, 0) + 1
        
        for alert in alerts_7d:
            alert_type = alert['alert_type']
            type_counts_7d[alert_type] = type_counts_7d.get(alert_type, 0) + 1
        
        return {
            'monitoring_active': self.monitoring_active,
            'monitoring_interval': self.monitoring_interval,
            'total_rules': len(self.alert_rules),
            'enabled_rules': len([r for r in self.alert_rules.values() if r.enabled]),
            'total_alerts': len(self.alert_history),
            'alerts_last_24h': len(alerts_24h),
            'alerts_last_7d': len(alerts_7d),
            'severity_counts_24h': severity_counts_24h,
            'severity_counts_7d': severity_counts_7d,
            'type_counts_24h': type_counts_24h,
            'type_counts_7d': type_counts_7d,
            'thresholds': self.thresholds,
            'rule_trigger_counts': {name: rule.trigger_count for name, rule in self.alert_rules.items()}
        }
    
    def get_recent_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts"""
        return sorted(self.alert_history, key=lambda x: x['timestamp'], reverse=True)[:limit]
    
    def clear_alert_history(self) -> int:
        """Clear alert history"""
        count = len(self.alert_history)
        self.alert_history.clear()
        self.logger.info(f"Cleared {count} alerts from history")
        return count