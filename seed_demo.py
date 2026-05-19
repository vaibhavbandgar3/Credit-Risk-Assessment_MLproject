"""
Seed a demo user with 4 loan applications in various statuses + transactions.
Run: python seed_demo.py
"""
from pymongo import MongoClient
from utils.auth_utils import hash_password
from datetime import datetime, timedelta
import random

client = MongoClient('mongodb://localhost:27017/')
db = client['credit_risk_db']

ACCOUNT = 'CRX00DEMO01'
EMAIL = 'demo@cradix.com'
PASSWORD = 'Demo@123'

# ── Remove old demo user data ────────────────────────────────────
db.users.delete_many({'account_number': ACCOUNT})
db.loan_applications.delete_many({'account_number': ACCOUNT})
db.transactions.delete_many({'account_number': ACCOUNT})
db.notifications.delete_many({'account_number': ACCOUNT})
db.kyc_requests.delete_many({'account_number': ACCOUNT})
print("✓ Cleaned old demo data")

# ── Create demo user ─────────────────────────────────────────────
db.users.insert_one({
    'account_number': ACCOUNT,
    'name': 'Rahul Sharma',
    'email': EMAIL,
    'phone': '9876543210',
    'password_hash': hash_password(PASSWORD),
    'role': 'user',
    'kyc_status': 'verified',
    'user_balance': 45000.00,
    'profile': None,
    'created_at': datetime.utcnow() - timedelta(days=90)
})
print(f"✓ Demo user created: {EMAIL} / {PASSWORD}")

# ── KYC (verified) ───────────────────────────────────────────────
db.kyc_requests.insert_one({
    'account_number': ACCOUNT,
    'photo': '',
    'status': 'verified',
    'remarks': 'Approved by admin',
    'submitted_at': datetime.utcnow() - timedelta(days=88)
})

# ── Loan 1: CLOSED (fully repaid) ───────────────────────────────
loan1_amt = 50000
loan1_emi = 4396.58
loan1_total = 52758.96
db.loan_applications.insert_one({
    'account_number': ACCOUNT,
    'inputs': {
        'age': '28', 'gender': 'M', 'owns_car': 'N', 'owns_house': 'N',
        'no_of_children': '0', 'net_yearly_income': '600000',
        'no_of_days_employed': '1200', 'occupation_type': 'Core staff',
        'total_family_members': '3', 'migrant_worker': '0',
        'yearly_debt_payments': '30000', 'credit_limit': '80000',
        'credit_limit_used_pct': '25', 'credit_score': '720',
        'prev_defaults': '0', 'default_in_last_6months': '0',
        'loan_amount': str(loan1_amt), 'tenure_months': '12',
    },
    'model_prediction': {
        'recommendation': 'approve',
        'probability': 0.18,
        'message': 'Based on your financial profile, your loan application meets our approval criteria.',
        'explanation': '',
        'top_features': [],
    },
    'bank_decision': {
        'status': 'approved',
        'remark': 'Good credit history. Approved.',
        'decided_by': 'CRXADMIN001',
        'decided_at': datetime.utcnow() - timedelta(days=82)
    },
    'loan_details': {
        'loan_amount': loan1_amt,
        'tenure_months': 12,
        'interest_rate': 10.5,
        'emi_amount': loan1_emi,
        'total_payable': loan1_total,
        'remaining_amount': 0,
        'emis_paid': 12,
        'status': 'closed',
        'next_emi_date': None,
        'disbursed_at': datetime.utcnow() - timedelta(days=80),
    },
    'created_at': datetime.utcnow() - timedelta(days=85)
})

# Transactions for loan 1
db.transactions.insert_one({
    'account_number': ACCOUNT, 'type': 'loan_credit',
    'amount': loan1_amt,
    'description': f'Loan disbursement of ₹{loan1_amt:,.2f}',
    'timestamp': datetime.utcnow() - timedelta(days=80)
})
for i in range(12):
    db.transactions.insert_one({
        'account_number': ACCOUNT, 'type': 'emi_payment',
        'amount': loan1_emi,
        'description': f'EMI payment of ₹{loan1_emi:,.2f}',
        'timestamp': datetime.utcnow() - timedelta(days=80 - (i+1)*7)
    })

# ── Loan 2: ACTIVE (partially paid) ─────────────────────────────
loan2_amt = 200000
loan2_emi = 17605.36
loan2_total = 211264.32
loan2_paid = 5
loan2_remaining = round(loan2_total - (loan2_emi * loan2_paid), 2)

db.loan_applications.insert_one({
    'account_number': ACCOUNT,
    'inputs': {
        'age': '28', 'gender': 'M', 'owns_car': 'Y', 'owns_house': 'N',
        'no_of_children': '0', 'net_yearly_income': '720000',
        'no_of_days_employed': '1500', 'occupation_type': 'Managers',
        'total_family_members': '3', 'migrant_worker': '0',
        'yearly_debt_payments': '45000', 'credit_limit': '150000',
        'credit_limit_used_pct': '35', 'credit_score': '740',
        'prev_defaults': '0', 'default_in_last_6months': '0',
        'loan_amount': str(loan2_amt), 'tenure_months': '12',
    },
    'model_prediction': {
        'recommendation': 'approve',
        'probability': 0.22,
        'message': 'Based on your financial profile, your loan application meets our approval criteria.',
        'explanation': '',
        'top_features': [],
    },
    'bank_decision': {
        'status': 'approved',
        'remark': 'Stable income, no defaults. Approved for full amount.',
        'decided_by': 'CRXADMIN001',
        'decided_at': datetime.utcnow() - timedelta(days=40)
    },
    'loan_details': {
        'loan_amount': loan2_amt,
        'tenure_months': 12,
        'interest_rate': 10.5,
        'emi_amount': loan2_emi,
        'total_payable': loan2_total,
        'remaining_amount': loan2_remaining,
        'emis_paid': loan2_paid,
        'status': 'active',
        'next_emi_date': datetime.utcnow() + timedelta(days=12),
        'disbursed_at': datetime.utcnow() - timedelta(days=38),
    },
    'created_at': datetime.utcnow() - timedelta(days=42)
})

db.transactions.insert_one({
    'account_number': ACCOUNT, 'type': 'loan_credit',
    'amount': loan2_amt,
    'description': f'Loan disbursement of ₹{loan2_amt:,.2f}',
    'timestamp': datetime.utcnow() - timedelta(days=38)
})
for i in range(loan2_paid):
    db.transactions.insert_one({
        'account_number': ACCOUNT, 'type': 'emi_payment',
        'amount': loan2_emi,
        'description': f'EMI payment of ₹{loan2_emi:,.2f}',
        'timestamp': datetime.utcnow() - timedelta(days=38 - (i+1)*7)
    })

# ── Loan 3: REJECTED by bank ────────────────────────────────────
db.loan_applications.insert_one({
    'account_number': ACCOUNT,
    'inputs': {
        'age': '28', 'gender': 'M', 'owns_car': 'Y', 'owns_house': 'N',
        'no_of_children': '1', 'net_yearly_income': '720000',
        'no_of_days_employed': '1500', 'occupation_type': 'Managers',
        'total_family_members': '4', 'migrant_worker': '0',
        'yearly_debt_payments': '180000', 'credit_limit': '150000',
        'credit_limit_used_pct': '78', 'credit_score': '580',
        'prev_defaults': '2', 'default_in_last_6months': '1',
        'loan_amount': '500000', 'tenure_months': '24',
    },
    'model_prediction': {
        'recommendation': 'reject',
        'probability': 0.81,
        'message': '',
        'explanation': 'Previous payment defaults were found on your financial record. '
                       'Your credit score is below the required threshold for loan approval. '
                       'Your debt-to-income ratio exceeds our acceptable threshold. '
                       'We recommend addressing these areas before reapplying.',
        'top_features': ['prev_defaults', 'credit_score', 'debt_to_income'],
    },
    'bank_decision': {
        'status': 'rejected',
        'remark': 'High default risk. Existing debt too high relative to income.',
        'decided_by': 'CRXADMIN001',
        'decided_at': datetime.utcnow() - timedelta(days=60)
    },
    'loan_details': {
        'loan_amount': 500000,
        'tenure_months': 24,
        'interest_rate': 10.5,
        'emi_amount': 23295.23,
        'total_payable': 559085.52,
        'remaining_amount': 559085.52,
        'emis_paid': 0,
        'status': 'rejected',
        'next_emi_date': None,
        'disbursed_at': None,
    },
    'created_at': datetime.utcnow() - timedelta(days=62)
})

# ── Loan 4: PENDING REVIEW ──────────────────────────────────────
db.loan_applications.insert_one({
    'account_number': ACCOUNT,
    'inputs': {
        'age': '29', 'gender': 'M', 'owns_car': 'Y', 'owns_house': 'Y',
        'no_of_children': '0', 'net_yearly_income': '900000',
        'no_of_days_employed': '1800', 'occupation_type': 'Managers',
        'total_family_members': '3', 'migrant_worker': '0',
        'yearly_debt_payments': '50000', 'credit_limit': '200000',
        'credit_limit_used_pct': '20', 'credit_score': '780',
        'prev_defaults': '0', 'default_in_last_6months': '0',
        'loan_amount': '300000', 'tenure_months': '18',
    },
    'model_prediction': {
        'recommendation': 'approve',
        'probability': 0.12,
        'message': 'Based on your financial profile, your loan application meets our approval criteria.',
        'explanation': '',
        'top_features': [],
    },
    'bank_decision': {
        'status': None,
        'remark': '',
        'decided_by': '',
        'decided_at': None
    },
    'loan_details': {
        'loan_amount': 300000,
        'tenure_months': 18,
        'interest_rate': 10.5,
        'emi_amount': 18210.45,
        'total_payable': 327788.10,
        'remaining_amount': 327788.10,
        'emis_paid': 0,
        'status': 'pending_review',
        'next_emi_date': None,
        'disbursed_at': None,
    },
    'created_at': datetime.utcnow() - timedelta(days=2)
})

# ── Some P2P Transfers ───────────────────────────────────────────
db.transactions.insert_one({
    'account_number': ACCOUNT, 'type': 'transfer_out',
    'amount': 5000, 'to_account': 'CRXADMIN001',
    'description': 'Transfer to CRXADMIN001 — Test transfer',
    'timestamp': datetime.utcnow() - timedelta(days=15)
})
db.transactions.insert_one({
    'account_number': ACCOUNT, 'type': 'transfer_in',
    'amount': 10000, 'from_account': 'CRXADMIN001',
    'description': 'Received from CRXADMIN001 — Refund',
    'timestamp': datetime.utcnow() - timedelta(days=10)
})

# ── Notifications ────────────────────────────────────────────────
notifs = [
    ('Your KYC has been verified. You can now apply for loans.', 'success', 88),
    ('Your loan application for ₹50,000.00 has been submitted.', 'info', 85),
    ('Your loan of ₹50,000.00 has been APPROVED by the bank.', 'success', 82),
    ('₹50,000.00 has been credited to your account.', 'success', 80),
    ('Loan fully repaid! Congratulations!', 'success', 10),
    ('Your loan of ₹500,000.00 has been REJECTED by the bank. Remark: High default risk.', 'danger', 60),
    ('Your loan application for ₹200,000.00 has been submitted.', 'info', 42),
    ('Your loan of ₹200,000.00 has been APPROVED by the bank.', 'success', 40),
    ('₹200,000.00 has been credited to your account.', 'success', 38),
    ('Your loan application for ₹300,000.00 has been submitted. Awaiting bank review.', 'info', 2),
]
for msg, ntype, days_ago in notifs:
    db.notifications.insert_one({
        'account_number': ACCOUNT,
        'message': msg,
        'type': ntype,
        'read': days_ago > 5,
        'created_at': datetime.utcnow() - timedelta(days=days_ago)
    })

print(f"✓ 4 loan applications seeded (closed, active, rejected, pending_review)")
print(f"✓ {12 + loan2_paid + 2 + 2} transactions seeded")
print(f"✓ {len(notifs)} notifications seeded")
print(f"\n  Login: {EMAIL} / {PASSWORD}")
print(f"  Account: {ACCOUNT}")
