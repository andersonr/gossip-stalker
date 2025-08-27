"""Helper utilities for Gossip Stalker application"""

import re
import hashlib
import secrets
import string
import json
import csv
import io
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Union, Tuple
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import base64
from decimal import Decimal

from .exceptions import ValidationException


class DateTimeHelper:
    """Date and time utilities"""
    
    @staticmethod
    def now() -> datetime:
        """Get current datetime"""
        return datetime.now()
    
    @staticmethod
    def today() -> date:
        """Get current date"""
        return date.today()
    
    @staticmethod
    def format_datetime(dt: datetime, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
        """Format datetime to string"""
        if not dt:
            return ''
        return dt.strftime(format_str)
    
    @staticmethod
    def format_date(d: date, format_str: str = '%Y-%m-%d') -> str:
        """Format date to string"""
        if not d:
            return ''
        return d.strftime(format_str)
    
    @staticmethod
    def parse_datetime(dt_str: str, format_str: str = '%Y-%m-%d %H:%M:%S') -> datetime:
        """Parse string to datetime"""
        return datetime.strptime(dt_str, format_str)
    
    @staticmethod
    def parse_date(date_str: str, format_str: str = '%Y-%m-%d') -> date:
        """Parse string to date"""
        return datetime.strptime(date_str, format_str).date()
    
    @staticmethod
    def get_date_range(days: int = 7, end_date: Optional[date] = None) -> Tuple[date, date]:
        """Get date range for the last N days"""
        if end_date is None:
            end_date = date.today()
        start_date = end_date - timedelta(days=days - 1)
        return start_date, end_date
    
    @staticmethod
    def get_week_range(target_date: Optional[date] = None) -> Tuple[date, date]:
        """Get start and end of week for given date"""
        if target_date is None:
            target_date = date.today()
        
        # Monday is 0, Sunday is 6
        days_since_monday = target_date.weekday()
        start_of_week = target_date - timedelta(days=days_since_monday)
        end_of_week = start_of_week + timedelta(days=6)
        
        return start_of_week, end_of_week
    
    @staticmethod
    def get_month_range(target_date: Optional[date] = None) -> Tuple[date, date]:
        """Get start and end of month for given date"""
        if target_date is None:
            target_date = date.today()
        
        start_of_month = target_date.replace(day=1)
        
        # Get last day of month
        if target_date.month == 12:
            next_month = target_date.replace(year=target_date.year + 1, month=1, day=1)
        else:
            next_month = target_date.replace(month=target_date.month + 1, day=1)
        
        end_of_month = next_month - timedelta(days=1)
        
        return start_of_month, end_of_month
    
    @staticmethod
    def time_ago(dt: datetime) -> str:
        """Get human-readable time ago string"""
        if not dt:
            return 'Never'
        
        now = datetime.now()
        diff = now - dt
        
        if diff.days > 0:
            if diff.days == 1:
                return '1 day ago'
            elif diff.days < 7:
                return f'{diff.days} days ago'
            elif diff.days < 30:
                weeks = diff.days // 7
                return f'{weeks} week{"s" if weeks > 1 else ""} ago'
            elif diff.days < 365:
                months = diff.days // 30
                return f'{months} month{"s" if months > 1 else ""} ago'
            else:
                years = diff.days // 365
                return f'{years} year{"s" if years > 1 else ""} ago'
        
        seconds = diff.seconds
        if seconds < 60:
            return 'Just now'
        elif seconds < 3600:
            minutes = seconds // 60
            return f'{minutes} minute{"s" if minutes > 1 else ""} ago'
        else:
            hours = seconds // 3600
            return f'{hours} hour{"s" if hours > 1 else ""} ago'
    
    @staticmethod
    def is_business_hours(dt: Optional[datetime] = None, 
                         start_hour: int = 9, end_hour: int = 17) -> bool:
        """Check if datetime is within business hours"""
        if dt is None:
            dt = datetime.now()
        
        # Check if it's a weekday (Monday = 0, Sunday = 6)
        if dt.weekday() >= 5:  # Saturday or Sunday
            return False
        
        # Check if it's within business hours
        return start_hour <= dt.hour < end_hour


class StringHelper:
    """String manipulation utilities"""
    
    @staticmethod
    def slugify(text: str) -> str:
        """Convert text to URL-friendly slug"""
        if not text:
            return ''
        
        # Convert to lowercase and replace spaces with hyphens
        text = text.lower().strip()
        text = re.sub(r'[^a-z0-9\s-]', '', text)
        text = re.sub(r'[\s-]+', '-', text)
        text = text.strip('-')
        
        return text
    
    @staticmethod
    def truncate(text: str, length: int = 100, suffix: str = '...') -> str:
        """Truncate text to specified length"""
        if not text or len(text) <= length:
            return text
        
        return text[:length - len(suffix)] + suffix
    
    @staticmethod
    def clean_username(username: str) -> str:
        """Clean Instagram username"""
        if not username:
            return ''
        
        # Remove @ symbol and whitespace
        username = username.strip().lstrip('@')
        
        # Remove invalid characters
        username = re.sub(r'[^a-zA-Z0-9._]', '', username)
        
        return username
    
    @staticmethod
    def mask_sensitive_data(text: str, mask_char: str = '*', 
                          visible_chars: int = 4) -> str:
        """Mask sensitive data (passwords, tokens, etc.)"""
        if not text or len(text) <= visible_chars:
            return mask_char * len(text) if text else ''
        
        visible_part = text[:visible_chars]
        masked_part = mask_char * (len(text) - visible_chars)
        
        return visible_part + masked_part
    
    @staticmethod
    def generate_random_string(length: int = 32, 
                             include_uppercase: bool = True,
                             include_lowercase: bool = True,
                             include_digits: bool = True,
                             include_symbols: bool = False) -> str:
        """Generate random string"""
        characters = ''
        
        if include_lowercase:
            characters += string.ascii_lowercase
        if include_uppercase:
            characters += string.ascii_uppercase
        if include_digits:
            characters += string.digits
        if include_symbols:
            characters += '!@#$%^&*()_+-=[]{}|;:,.<>?'
        
        if not characters:
            raise ValueError("At least one character type must be included")
        
        return ''.join(secrets.choice(characters) for _ in range(length))
    
    @staticmethod
    def extract_hashtags(text: str) -> List[str]:
        """Extract hashtags from text"""
        if not text:
            return []
        
        hashtag_pattern = r'#([a-zA-Z0-9_]+)'
        hashtags = re.findall(hashtag_pattern, text)
        
        return list(set(hashtags))  # Remove duplicates
    
    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """Extract mentions from text"""
        if not text:
            return []
        
        mention_pattern = r'@([a-zA-Z0-9_.]+)'
        mentions = re.findall(mention_pattern, text)
        
        return list(set(mentions))  # Remove duplicates
    
    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Extract URLs from text"""
        if not text:
            return []
        
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        
        return list(set(urls))  # Remove duplicates


class NumberHelper:
    """Number formatting utilities"""
    
    @staticmethod
    def format_number(number: Union[int, float], precision: int = 0) -> str:
        """Format number with thousands separators"""
        if number is None:
            return '0'
        
        if precision > 0:
            return f"{number:,.{precision}f}"
        else:
            return f"{int(number):,}"
    
    @staticmethod
    def format_large_number(number: Union[int, float]) -> str:
        """Format large numbers with K, M, B suffixes"""
        if number is None:
            return '0'
        
        abs_number = abs(number)
        
        if abs_number >= 1_000_000_000:
            return f"{number / 1_000_000_000:.1f}B"
        elif abs_number >= 1_000_000:
            return f"{number / 1_000_000:.1f}M"
        elif abs_number >= 1_000:
            return f"{number / 1_000:.1f}K"
        else:
            return str(int(number))
    
    @staticmethod
    def format_percentage(value: Union[int, float], total: Union[int, float], 
                         precision: int = 1) -> str:
        """Format percentage"""
        if not total or total == 0:
            return '0%'
        
        percentage = (value / total) * 100
        return f"{percentage:.{precision}f}%"
    
    @staticmethod
    def calculate_growth_rate(old_value: Union[int, float], 
                            new_value: Union[int, float]) -> float:
        """Calculate growth rate percentage"""
        if not old_value or old_value == 0:
            return 0.0 if new_value == 0 else 100.0
        
        return ((new_value - old_value) / old_value) * 100
    
    @staticmethod
    def safe_divide(numerator: Union[int, float], 
                   denominator: Union[int, float], 
                   default: Union[int, float] = 0) -> Union[int, float]:
        """Safe division with default value for zero denominator"""
        if not denominator or denominator == 0:
            return default
        
        return numerator / denominator


class HashHelper:
    """Hashing utilities"""
    
    @staticmethod
    def md5_hash(text: str) -> str:
        """Generate MD5 hash"""
        return hashlib.md5(text.encode()).hexdigest()
    
    @staticmethod
    def sha256_hash(text: str) -> str:
        """Generate SHA256 hash"""
        return hashlib.sha256(text.encode()).hexdigest()
    
    @staticmethod
    def generate_token(length: int = 32) -> str:
        """Generate secure random token"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
        """Hash password with salt"""
        if salt is None:
            salt = secrets.token_hex(16)
        
        # Combine password and salt
        salted_password = password + salt
        
        # Hash with SHA256
        hashed = hashlib.sha256(salted_password.encode()).hexdigest()
        
        return hashed, salt
    
    @staticmethod
    def verify_password(password: str, hashed_password: str, salt: str) -> bool:
        """Verify password against hash"""
        test_hash, _ = HashHelper.hash_password(password, salt)
        return test_hash == hashed_password


class FileHelper:
    """File handling utilities"""
    
    @staticmethod
    def ensure_directory(path: Union[str, Path]) -> Path:
        """Ensure directory exists"""
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def get_file_size(file_path: Union[str, Path]) -> int:
        """Get file size in bytes"""
        return Path(file_path).stat().st_size
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """Format file size in human-readable format"""
        if size_bytes == 0:
            return '0 B'
        
        size_names = ['B', 'KB', 'MB', 'GB', 'TB']
        i = 0
        
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    @staticmethod
    def read_json_file(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Read JSON file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @staticmethod
    def write_json_file(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
        """Write JSON file"""
        FileHelper.ensure_directory(Path(file_path).parent)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    
    @staticmethod
    def read_csv_file(file_path: Union[str, Path]) -> List[Dict[str, Any]]:
        """Read CSV file"""
        data = []
        
        with open(file_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        
        return data
    
    @staticmethod
    def write_csv_file(data: List[Dict[str, Any]], file_path: Union[str, Path]) -> None:
        """Write CSV file"""
        if not data:
            return
        
        FileHelper.ensure_directory(Path(file_path).parent)
        
        with open(file_path, 'w', encoding='utf-8', newline='') as f:
            fieldnames = data[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)


class URLHelper:
    """URL utilities"""
    
    @staticmethod
    def parse_instagram_url(url: str) -> Optional[str]:
        """Extract username from Instagram URL"""
        if not url:
            return None
        
        # Handle various Instagram URL formats
        patterns = [
            r'instagram\.com/([a-zA-Z0-9_.]+)/?',
            r'instagram\.com/p/[^/]+/.*?tagged/([a-zA-Z0-9_.]+)',
            r'@([a-zA-Z0-9_.]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    @staticmethod
    def build_instagram_url(username: str) -> str:
        """Build Instagram profile URL"""
        username = StringHelper.clean_username(username)
        return f"https://instagram.com/{username}"
    
    @staticmethod
    def parse_query_params(url: str) -> Dict[str, List[str]]:
        """Parse query parameters from URL"""
        parsed = urlparse(url)
        return parse_qs(parsed.query)
    
    @staticmethod
    def build_api_url(base_url: str, endpoint: str, **params) -> str:
        """Build API URL with parameters"""
        url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        if params:
            query_params = []
            for key, value in params.items():
                if value is not None:
                    query_params.append(f"{key}={value}")
            
            if query_params:
                url += '?' + '&'.join(query_params)
        
        return url


class DataHelper:
    """Data manipulation utilities"""
    
    @staticmethod
    def flatten_dict(data: Dict[str, Any], separator: str = '.') -> Dict[str, Any]:
        """Flatten nested dictionary"""
        def _flatten(obj, parent_key=''):
            items = []
            
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_key = f"{parent_key}{separator}{key}" if parent_key else key
                    items.extend(_flatten(value, new_key).items())
            else:
                return {parent_key: obj}
            
            return dict(items)
        
        return _flatten(data)
    
    @staticmethod
    def group_by(data: List[Dict[str, Any]], key: str) -> Dict[str, List[Dict[str, Any]]]:
        """Group list of dictionaries by key"""
        groups = {}
        
        for item in data:
            group_key = item.get(key)
            if group_key not in groups:
                groups[group_key] = []
            groups[group_key].append(item)
        
        return groups
    
    @staticmethod
    def sort_by_key(data: List[Dict[str, Any]], key: str, reverse: bool = False) -> List[Dict[str, Any]]:
        """Sort list of dictionaries by key"""
        return sorted(data, key=lambda x: x.get(key, 0), reverse=reverse)
    
    @staticmethod
    def filter_by_criteria(data: List[Dict[str, Any]], **criteria) -> List[Dict[str, Any]]:
        """Filter list of dictionaries by criteria"""
        filtered_data = []
        
        for item in data:
            match = True
            for key, value in criteria.items():
                if item.get(key) != value:
                    match = False
                    break
            
            if match:
                filtered_data.append(item)
        
        return filtered_data
    
    @staticmethod
    def paginate_data(data: List[Any], page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Paginate data"""
        total = len(data)
        start = (page - 1) * per_page
        end = start + per_page
        
        items = data[start:end]
        
        return {
            'items': items,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page,
            'has_prev': page > 1,
            'has_next': end < total,
            'prev_num': page - 1 if page > 1 else None,
            'next_num': page + 1 if end < total else None
        }
    
    @staticmethod
    def calculate_statistics(data: List[Union[int, float]]) -> Dict[str, float]:
        """Calculate basic statistics"""
        if not data:
            return {
                'count': 0,
                'sum': 0,
                'mean': 0,
                'median': 0,
                'min': 0,
                'max': 0
            }
        
        sorted_data = sorted(data)
        count = len(data)
        total = sum(data)
        mean = total / count
        
        # Calculate median
        if count % 2 == 0:
            median = (sorted_data[count // 2 - 1] + sorted_data[count // 2]) / 2
        else:
            median = sorted_data[count // 2]
        
        return {
            'count': count,
            'sum': total,
            'mean': mean,
            'median': median,
            'min': min(data),
            'max': max(data)
        }


class EncodingHelper:
    """Encoding/decoding utilities"""
    
    @staticmethod
    def base64_encode(data: Union[str, bytes]) -> str:
        """Base64 encode data"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        return base64.b64encode(data).decode('utf-8')
    
    @staticmethod
    def base64_decode(encoded_data: str) -> bytes:
        """Base64 decode data"""
        return base64.b64decode(encoded_data)
    
    @staticmethod
    def url_safe_encode(data: Union[str, bytes]) -> str:
        """URL-safe base64 encode"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        return base64.urlsafe_b64encode(data).decode('utf-8')
    
    @staticmethod
    def url_safe_decode(encoded_data: str) -> bytes:
        """URL-safe base64 decode"""
        return base64.urlsafe_b64decode(encoded_data)