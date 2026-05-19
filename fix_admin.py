"""Fix admin password and verify."""
from pymongo import MongoClient
from utils.auth_utils import hash_password, verify_password

client = MongoClient('mongodb://localhost:27017/')
db = client['credit_risk_db']

# Delete all admin users and recreate cleanly
db.users.delete_many({'role': 'admin'})
print("Deleted old admin accounts")

from datetime import datetime
new_hash = hash_password('Admin@123')
db.users.insert_one({
    'account_number': 'CRXADMIN001',
    'name': 'Cradix Admin',
    'email': 'admin@cradix.com',
    'phone': '9999999999',
    'password_hash': new_hash,
    'role': 'admin',
    'kyc_status': 'verified',
    'user_balance': 0,
    'profile': None,
    'created_at': datetime.utcnow()
})

# Verify
user = db.users.find_one({'email': 'admin@cradix.com'})
ok = verify_password('Admin@123', user['password_hash'])
print(f"Admin created: {user['account_number']}")
print(f"Role: {user['role']}")
print(f"Password verify: {'PASS' if ok else 'FAIL'}")
