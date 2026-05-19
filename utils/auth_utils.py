"""
Cradix - Authentication Utilities
Password hashing, session management, account number generation
"""

import hashlib
import secrets
import re
from datetime import datetime
from functools import wraps
from flask import session, redirect, url_for, flash


def hash_password(password):
    """Hash password with PBKDF2-HMAC-SHA256 + random salt."""
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        'sha256', password.encode(), salt.encode(), 100000
    )
    return f"{salt}:{hashed.hex()}"


def verify_password(password, stored_hash):
    """Verify password against stored hash."""
    try:
        salt, hash_hex = stored_hash.split(':')
        hashed = hashlib.pbkdf2_hmac(
            'sha256', password.encode(), salt.encode(), 100000
        )
        return hashed.hex() == hash_hex
    except Exception:
        return False


def generate_account_number():
    """Generate unique account number like CRX-XXXXXXXX."""
    return "CRX" + secrets.token_hex(4).upper()


def validate_email(email):
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone):
    """Validate Indian phone number (10 digits starting with 6-9)."""
    pattern = r'^[6-9]\d{9}$'
    return bool(re.match(pattern, str(phone)))


def validate_password(password):
    """Validate password strength: min 8 chars, 1 upper, 1 lower, 1 digit."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit."
    return True, "OK"


def login_required(f):
    """Decorator: require user to be logged in."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'account_number' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: require admin role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'account_number' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Administrator access required.', 'danger')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated
