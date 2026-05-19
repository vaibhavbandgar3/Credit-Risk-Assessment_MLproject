"""Full database reset and fix for Cradix."""
from pymongo import MongoClient
from utils.auth_utils import hash_password
from datetime import datetime

client = MongoClient('mongodb://localhost:27017/')

# Drop and recreate the entire database
client.drop_database('credit_risk_db')
print("✓ Old database dropped")

db = client['credit_risk_db']

# 1. Bank account
db.bank_account.insert_one({
    'total_balance': 1_000_000_000,
    'created_at': datetime.utcnow()
})
print("✓ Bank account created (₹100 Crore)")

# 2. Admin user
pwd_hash = hash_password('Admin@123')
db.users.insert_one({
    'account_number': 'CRXADMIN001',
    'name': 'Cradix Admin',
    'email': 'admin@cradix.com',
    'phone': '9999999999',
    'password_hash': pwd_hash,
    'role': 'admin',
    'kyc_status': 'verified',
    'user_balance': 0,
    'profile': None,
    'created_at': datetime.utcnow()
})
print("✓ Admin user created")

# 3. Indexes
db.users.create_index('account_number', unique=True)
db.users.create_index('email', unique=True)
print("✓ Indexes created")

# Verify
from utils.auth_utils import verify_password
user = db.users.find_one({'email': 'admin@cradix.com'})
ok = verify_password('Admin@123', user['password_hash'])
print(f"✓ Password verification: {'PASS' if ok else 'FAIL'}")
print(f"\nLogin: admin@cradix.com / Admin@123")
