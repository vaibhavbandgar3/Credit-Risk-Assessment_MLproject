"""
Cradix - Transaction Utilities
EMI calculation, loan disbursement, balance operations with atomic safety
"""

from datetime import datetime, timedelta
import math


def calculate_emi(principal, annual_rate, tenure_months):
    """
    Calculate EMI using standard formula:
    EMI = [P × R × (1+R)^N] / [(1+R)^N – 1]
    """
    if tenure_months <= 0:
        return principal
    if annual_rate == 0:
        return round(principal / tenure_months, 2)

    r = annual_rate / (12 * 100)  # Monthly interest rate
    n = tenure_months
    emi = (principal * r * math.pow(1 + r, n)) / (math.pow(1 + r, n) - 1)
    return round(emi, 2)


def calculate_total_payable(emi, tenure_months):
    """Calculate total payable amount."""
    return round(emi * tenure_months, 2)


def disburse_loan(db, account_number, loan_amount):
    """Atomically transfer money from bank to user account."""
    # Check bank has enough funds
    bank = db.bank_account.find_one()
    if not bank or bank.get('total_balance', 0) < loan_amount:
        return False, 'Insufficient bank funds for disbursement.'

    # Atomic bank deduction
    result = db.bank_account.update_one(
        {'total_balance': {'$gte': loan_amount}},
        {'$inc': {'total_balance': -loan_amount}}
    )

    if result.modified_count == 0:
        return False, 'Bank fund deduction failed. Please retry.'

    # Add to user balance (atomic)
    db.users.update_one(
        {'account_number': account_number},
        {'$inc': {'user_balance': loan_amount}}
    )

    # Record transaction
    db.transactions.insert_one({
        'account_number': account_number,
        'type': 'loan_credit',
        'amount': loan_amount,
        'description': f'Loan disbursement of ₹{loan_amount:,.2f}',
        'timestamp': datetime.utcnow()
    })

    return True, 'Loan disbursed successfully.'


def deduct_emi(db, account_number, emi_amount, loan_id):
    """Atomically deduct EMI from user balance and credit to bank."""
    # Atomic user deduction
    result = db.users.update_one(
        {
            'account_number': account_number,
            'user_balance': {'$gte': emi_amount}
        },
        {'$inc': {'user_balance': -emi_amount}}
    )

    if result.modified_count == 0:
        return False

    # Add to bank balance (atomic)
    db.bank_account.update_one(
        {},
        {'$inc': {'total_balance': emi_amount}}
    )

    # Record transaction
    db.transactions.insert_one({
        'account_number': account_number,
        'type': 'emi_payment',
        'amount': emi_amount,
        'loan_id': str(loan_id),
        'description': f'EMI payment of ₹{emi_amount:,.2f}',
        'timestamp': datetime.utcnow()
    })

    return True


def pay_full_loan(db, account_number, remaining_amount, loan_id):
    """Pay remaining loan amount in full."""
    if remaining_amount <= 0:
        return False, 'No remaining amount to pay.'

    # Atomic user deduction
    result = db.users.update_one(
        {
            'account_number': account_number,
            'user_balance': {'$gte': remaining_amount}
        },
        {'$inc': {'user_balance': -remaining_amount}}
    )

    if result.modified_count == 0:
        return False, 'Insufficient balance to pay full loan amount.'

    # Add to bank
    db.bank_account.update_one(
        {},
        {'$inc': {'total_balance': remaining_amount}}
    )

    # Record transaction
    db.transactions.insert_one({
        'account_number': account_number,
        'type': 'loan_closure',
        'amount': remaining_amount,
        'loan_id': str(loan_id),
        'description': f'Full loan repayment of ₹{remaining_amount:,.2f}',
        'timestamp': datetime.utcnow()
    })

    return True, 'Loan repaid successfully.'


def get_next_emi_date():
    """Get the next EMI due date (30 days from now)."""
    return datetime.utcnow() + timedelta(days=30)


def transfer_money(db, sender_account, receiver_account, amount, note=''):
    """Atomically transfer money between two user accounts."""
    if amount <= 0:
        return False, 'Amount must be greater than zero.'

    if sender_account == receiver_account:
        return False, 'Cannot transfer to your own account.'

    # Check receiver exists
    receiver = db.users.find_one({'account_number': receiver_account})
    if not receiver:
        return False, 'Recipient account not found.'

    # Atomic sender deduction (only if balance >= amount)
    result = db.users.update_one(
        {
            'account_number': sender_account,
            'user_balance': {'$gte': amount}
        },
        {'$inc': {'user_balance': -amount}}
    )

    if result.modified_count == 0:
        return False, 'Insufficient balance.'

    # Atomic receiver credit
    db.users.update_one(
        {'account_number': receiver_account},
        {'$inc': {'user_balance': amount}}
    )

    desc = f'Transfer to {receiver_account}'
    if note:
        desc += f' — {note}'

    # Record sender transaction (debit)
    db.transactions.insert_one({
        'account_number': sender_account,
        'type': 'transfer_out',
        'amount': amount,
        'to_account': receiver_account,
        'description': desc,
        'timestamp': datetime.utcnow()
    })

    # Record receiver transaction (credit)
    db.transactions.insert_one({
        'account_number': receiver_account,
        'type': 'transfer_in',
        'amount': amount,
        'from_account': sender_account,
        'description': f'Received from {sender_account}' + (f' — {note}' if note else ''),
        'timestamp': datetime.utcnow()
    })

    return True, receiver.get('name', 'User')

