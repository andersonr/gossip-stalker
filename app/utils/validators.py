"""Data validation utilities for Gossip Stalker application"""

import re
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Union
from urllib.parse import urlparse

from .exceptions import (
    ValidationException,
    InvalidUsernameException,
    InvalidDateRangeException,
    InvalidAPIRequestException
)


class DataValidator:
    """Data validation utilities"""
    
    # Instagram username pattern
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9._]{1,30}$')
    
    # Email pattern
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    
    # URL pattern
    URL_PATTERN = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+'  # domain...
        r'(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # host...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    @staticmethod
    def validate_instagram_username(username: str) -> str:
        """Validate Instagram username format"""
        if not username:
            raise InvalidUsernameException("Username cannot be empty")
        
        # Remove @ if present
        username = username.lstrip('@')
        
        if not DataValidator.USERNAME_PATTERN.match(username):
            raise InvalidUsernameException(username)
        
        # Check for reserved usernames
        reserved_usernames = {
            'admin', 'api', 'www', 'mail', 'ftp', 'localhost',
            'instagram', 'support', 'help', 'about', 'privacy',
            'terms', 'security', 'blog', 'press', 'legal'
        }
        
        if username.lower() in reserved_usernames:
            raise InvalidUsernameException(f"Username '{username}' is reserved")
        
        return username
    
    @staticmethod
    def validate_usernames_list(usernames: List[str]) -> List[str]:
        """Validate a list of Instagram usernames"""
        if not usernames:
            raise ValidationException("Usernames list cannot be empty", 'EMPTY_USERNAMES_LIST')
        
        if len(usernames) > 1000:
            raise ValidationException("Too many usernames (max: 1000)", 'TOO_MANY_USERNAMES')
        
        validated_usernames = []
        for username in usernames:
            try:
                validated_username = DataValidator.validate_instagram_username(username)
                if validated_username not in validated_usernames:
                    validated_usernames.append(validated_username)
            except InvalidUsernameException:
                continue  # Skip invalid usernames
        
        if not validated_usernames:
            raise ValidationException("No valid usernames found", 'NO_VALID_USERNAMES')
        
        return validated_usernames
    
    @staticmethod
    def validate_date(date_str: str, date_format: str = '%Y-%m-%d') -> date:
        """Validate date string and convert to date object"""
        if not date_str:
            raise ValidationException("Date cannot be empty", 'EMPTY_DATE')
        
        try:
            return datetime.strptime(date_str, date_format).date()
        except ValueError as e:
            raise ValidationException(f"Invalid date format: {date_str}", 'INVALID_DATE_FORMAT')
    
    @staticmethod
    def validate_date_range(start_date: str, end_date: str, 
                          date_format: str = '%Y-%m-%d', 
                          max_days: int = 365) -> tuple[date, date]:
        """Validate date range"""
        start = DataValidator.validate_date(start_date, date_format)
        end = DataValidator.validate_date(end_date, date_format)
        
        if start > end:
            raise InvalidDateRangeException(start_date, end_date)
        
        # Check if range is too large
        if (end - start).days > max_days:
            raise ValidationException(
                f"Date range too large (max: {max_days} days)",
                'DATE_RANGE_TOO_LARGE'
            )
        
        # Check if dates are in the future
        today = date.today()
        if start > today:
            raise ValidationException("Start date cannot be in the future", 'FUTURE_START_DATE')
        
        if end > today:
            end = today  # Adjust end date to today
        
        return start, end
    
    @staticmethod
    def validate_pagination(page: Union[str, int], per_page: Union[str, int], 
                          max_per_page: int = 100) -> tuple[int, int]:
        """Validate pagination parameters"""
        try:
            page = int(page) if page else 1
            per_page = int(per_page) if per_page else 20
        except (ValueError, TypeError):
            raise ValidationException("Invalid pagination parameters", 'INVALID_PAGINATION')
        
        if page < 1:
            page = 1
        
        if per_page < 1:
            per_page = 20
        elif per_page > max_per_page:
            per_page = max_per_page
        
        return page, per_page
    
    @staticmethod
    def validate_event_type(event_type: str) -> str:
        """Validate event type"""
        valid_types = {'follow', 'unfollow', 'all'}
        
        if not event_type:
            return 'all'
        
        event_type = event_type.lower()
        if event_type not in valid_types:
            raise ValidationException(f"Invalid event type: {event_type}", 'INVALID_EVENT_TYPE')
        
        return event_type
    
    @staticmethod
    def validate_sort_params(sort_by: str, sort_order: str, 
                           valid_fields: List[str]) -> tuple[str, str]:
        """Validate sorting parameters"""
        if not sort_by:
            sort_by = valid_fields[0] if valid_fields else 'id'
        
        if sort_by not in valid_fields:
            raise ValidationException(f"Invalid sort field: {sort_by}", 'INVALID_SORT_FIELD')
        
        if not sort_order:
            sort_order = 'desc'
        
        sort_order = sort_order.lower()
        if sort_order not in ['asc', 'desc']:
            raise ValidationException(f"Invalid sort order: {sort_order}", 'INVALID_SORT_ORDER')
        
        return sort_by, sort_order
    
    @staticmethod
    def validate_email(email: str) -> str:
        """Validate email address"""
        if not email:
            raise ValidationException("Email cannot be empty", 'EMPTY_EMAIL')
        
        if not DataValidator.EMAIL_PATTERN.match(email):
            raise ValidationException(f"Invalid email format: {email}", 'INVALID_EMAIL')
        
        return email.lower()
    
    @staticmethod
    def validate_url(url: str) -> str:
        """Validate URL format"""
        if not url:
            raise ValidationException("URL cannot be empty", 'EMPTY_URL')
        
        if not DataValidator.URL_PATTERN.match(url):
            raise ValidationException(f"Invalid URL format: {url}", 'INVALID_URL')
        
        return url
    
    @staticmethod
    def validate_profile_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate profile data"""
        required_fields = ['username']
        validated_data = {}
        
        # Check required fields
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValidationException(f"Missing required field: {field}", 'MISSING_REQUIRED_FIELD')
        
        # Validate username
        validated_data['username'] = DataValidator.validate_instagram_username(data['username'])
        
        # Validate optional fields
        if 'full_name' in data:
            validated_data['full_name'] = str(data['full_name'])[:150] if data['full_name'] else None
        
        if 'bio' in data:
            validated_data['bio'] = str(data['bio'])[:500] if data['bio'] else None
        
        if 'profile_pic_url' in data and data['profile_pic_url']:
            try:
                validated_data['profile_pic_url'] = DataValidator.validate_url(data['profile_pic_url'])
            except ValidationException:
                validated_data['profile_pic_url'] = None
        
        # Validate numeric fields
        numeric_fields = ['followers_count', 'following_count', 'posts_count']
        for field in numeric_fields:
            if field in data:
                try:
                    value = int(data[field]) if data[field] is not None else 0
                    validated_data[field] = max(0, value)  # Ensure non-negative
                except (ValueError, TypeError):
                    validated_data[field] = 0
        
        # Validate boolean fields
        boolean_fields = ['is_verified', 'is_private', 'is_active']
        for field in boolean_fields:
            if field in data:
                validated_data[field] = bool(data[field])
        
        return validated_data
    
    @staticmethod
    def validate_event_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate event data"""
        required_fields = ['event_type', 'follower_username', 'following_username']
        validated_data = {}
        
        # Check required fields
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValidationException(f"Missing required field: {field}", 'MISSING_REQUIRED_FIELD')
        
        # Validate event type
        validated_data['event_type'] = DataValidator.validate_event_type(data['event_type'])
        if validated_data['event_type'] == 'all':
            raise ValidationException("Event type cannot be 'all'", 'INVALID_EVENT_TYPE')
        
        # Validate usernames
        validated_data['follower_username'] = DataValidator.validate_instagram_username(
            data['follower_username']
        )
        validated_data['following_username'] = DataValidator.validate_instagram_username(
            data['following_username']
        )
        
        # Validate that follower and following are different
        if validated_data['follower_username'] == validated_data['following_username']:
            raise ValidationException(
                "Follower and following cannot be the same user",
                'SAME_USER_EVENT'
            )
        
        # Validate timestamp
        if 'detected_at' in data and data['detected_at']:
            if isinstance(data['detected_at'], str):
                try:
                    validated_data['detected_at'] = datetime.fromisoformat(
                        data['detected_at'].replace('Z', '+00:00')
                    )
                except ValueError:
                    validated_data['detected_at'] = datetime.now()
            elif isinstance(data['detected_at'], datetime):
                validated_data['detected_at'] = data['detected_at']
            else:
                validated_data['detected_at'] = datetime.now()
        else:
            validated_data['detected_at'] = datetime.now()
        
        return validated_data
    
    @staticmethod
    def validate_api_filters(filters: Dict[str, Any]) -> Dict[str, Any]:
        """Validate API filter parameters"""
        validated_filters = {}
        
        # Validate date filters
        if 'start_date' in filters and 'end_date' in filters:
            if filters['start_date'] and filters['end_date']:
                start_date, end_date = DataValidator.validate_date_range(
                    filters['start_date'], filters['end_date']
                )
                validated_filters['start_date'] = start_date
                validated_filters['end_date'] = end_date
        
        # Validate event type filter
        if 'event_type' in filters:
            validated_filters['event_type'] = DataValidator.validate_event_type(
                filters['event_type']
            )
        
        # Validate username filters
        username_fields = ['follower_username', 'following_username', 'username']
        for field in username_fields:
            if field in filters and filters[field]:
                try:
                    validated_filters[field] = DataValidator.validate_instagram_username(
                        filters[field]
                    )
                except InvalidUsernameException:
                    pass  # Skip invalid usernames in filters
        
        # Validate boolean filters
        boolean_fields = ['is_verified', 'is_private', 'is_active']
        for field in boolean_fields:
            if field in filters and filters[field] is not None:
                validated_filters[field] = bool(filters[field])
        
        # Validate numeric filters
        numeric_fields = ['min_followers', 'max_followers', 'min_following', 'max_following']
        for field in numeric_fields:
            if field in filters and filters[field] is not None:
                try:
                    value = int(filters[field])
                    validated_filters[field] = max(0, value)
                except (ValueError, TypeError):
                    pass  # Skip invalid numeric values
        
        return validated_filters
    
    @staticmethod
    def sanitize_string(text: str, max_length: int = None, 
                       allow_html: bool = False) -> str:
        """Sanitize string input"""
        if not text:
            return ''
        
        text = str(text).strip()
        
        if not allow_html:
            # Remove HTML tags
            text = re.sub(r'<[^>]+>', '', text)
        
        # Remove control characters
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
        
        if max_length and len(text) > max_length:
            text = text[:max_length]
        
        return text
    
    @staticmethod
    def validate_search_query(query: str) -> str:
        """Validate search query"""
        if not query:
            raise ValidationException("Search query cannot be empty", 'EMPTY_SEARCH_QUERY')
        
        query = DataValidator.sanitize_string(query, max_length=100)
        
        if len(query) < 2:
            raise ValidationException(
                "Search query must be at least 2 characters long",
                'SEARCH_QUERY_TOO_SHORT'
            )
        
        return query


# Validation decorators
def validate_request_data(validation_func):
    """Decorator to validate request data"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Assume first argument after self is request data
            if len(args) > 1:
                try:
                    args = list(args)
                    args[1] = validation_func(args[1])
                except ValidationException:
                    raise
                except Exception as e:
                    raise ValidationException(f"Validation error: {e}", 'VALIDATION_ERROR')
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


def validate_api_params(**param_validators):
    """Decorator to validate API parameters"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            for param_name, validator in param_validators.items():
                if param_name in kwargs:
                    try:
                        kwargs[param_name] = validator(kwargs[param_name])
                    except ValidationException:
                        raise
                    except Exception as e:
                        raise InvalidAPIRequestException(
                            f"Invalid parameter '{param_name}': {e}"
                        )
            
            return func(*args, **kwargs)
        return wrapper
    return decorator