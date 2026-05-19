"""
Cradix - Notification Utilities
Create and retrieve user notifications
"""

from datetime import datetime


def create_notification(db, account_number, message, notif_type='info'):
    """Create a notification for a user.
    Types: info, success, warning, danger
    """
    db.notifications.insert_one({
        'account_number': account_number,
        'message': message,
        'type': notif_type,
        'read': False,
        'created_at': datetime.utcnow()
    })


def get_notifications(db, account_number, limit=30):
    """Get recent notifications for a user."""
    return list(
        db.notifications.find(
            {'account_number': account_number}
        ).sort('created_at', -1).limit(limit)
    )


def get_unread_count(db, account_number):
    """Get count of unread notifications."""
    return db.notifications.count_documents({
        'account_number': account_number,
        'read': False
    })


def mark_all_read(db, account_number):
    """Mark all notifications as read for a user."""
    db.notifications.update_many(
        {'account_number': account_number, 'read': False},
        {'$set': {'read': True}}
    )
