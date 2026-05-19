"""
Cradix - Scheduler Utilities
Background EMI auto-deduction scheduler
"""

from datetime import datetime, timedelta
from utils.transaction_utils import deduct_emi
from utils.notification_utils import create_notification


def check_emi_payments(app, db):
    """
    Daily EMI check job.
    For each active loan with a due date <= today:
      - Attempt EMI deduction
      - Update loan state
      - Send notification
    """
    with app.app_context():
        today = datetime.utcnow()

        active_loans = list(db.loan_applications.find({
            'loan_details.status': {'$in': ['active', 'overdue']},
            'loan_details.next_emi_date': {'$lte': today}
        }))

        for loan in active_loans:
            account_number = loan['account_number']
            loan_details = loan.get('loan_details', {})
            emi = loan_details.get('emi_amount', 0)
            paid = loan_details.get('emis_paid', 0)
            total = loan_details.get('tenure_months', 0)
            remaining = loan_details.get('remaining_amount', 0)

            if paid >= total or remaining <= 0:
                db.loan_applications.update_one(
                    {'_id': loan['_id']},
                    {'$set': {'loan_details.status': 'closed'}}
                )
                create_notification(
                    db, account_number,
                    'Congratulations! Your loan has been fully repaid.',
                    'success'
                )
                continue

            # Attempt EMI deduction
            actual_emi = min(emi, remaining)
            success = deduct_emi(db, account_number, actual_emi, loan['_id'])

            if success:
                new_paid = paid + 1
                new_remaining = max(0, remaining - actual_emi)
                next_date = today + timedelta(days=30)
                new_status = 'closed' if (new_paid >= total or new_remaining <= 0) else 'active'

                db.loan_applications.update_one(
                    {'_id': loan['_id']},
                    {'$set': {
                        'loan_details.emis_paid': new_paid,
                        'loan_details.remaining_amount': round(new_remaining, 2),
                        'loan_details.next_emi_date': next_date,
                        'loan_details.status': new_status
                    }}
                )

                if new_status == 'closed':
                    create_notification(
                        db, account_number,
                        f'Final EMI of ₹{actual_emi:,.2f} deducted. Your loan is now fully closed!',
                        'success'
                    )
                else:
                    create_notification(
                        db, account_number,
                        f'EMI of ₹{actual_emi:,.2f} deducted successfully. ({new_paid}/{total} paid)',
                        'success'
                    )
            else:
                # Mark as overdue
                db.loan_applications.update_one(
                    {'_id': loan['_id']},
                    {'$set': {'loan_details.status': 'overdue'}}
                )
                create_notification(
                    db, account_number,
                    f'EMI payment of ₹{emi:,.2f} failed — insufficient balance. '
                    f'Your loan is now overdue. Please make a manual payment.',
                    'danger'
                )
