"""
Cradix — Credit decoded. Decisions explained.
Main Flask Application
"""

import os
import random
import secrets
from datetime import datetime, timedelta

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify
)
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.utils import secure_filename

from utils.auth_utils import (
    hash_password, verify_password, generate_account_number,
    validate_email, validate_phone, validate_password,
    login_required, admin_required
)
from utils.model_utils import (
    load_model, validate_inputs, create_input_dataframe, predict
)
from utils.transaction_utils import (
    calculate_emi, calculate_total_payable, disburse_loan,
    deduct_emi, pay_full_loan, get_next_emi_date, transfer_money
)
from utils.notification_utils import (
    create_notification, get_notifications, get_unread_count, mark_all_read
)

# ─── App Config ──────────────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['UPLOAD_FOLDER'] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads'
)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
ANNUAL_INTEREST_RATE = 10.5  # 10.5% p.a.

# ─── MongoDB ─────────────────────────────────────────────────────────────────

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['credit_risk_db']


def init_db():
    """Initialize database with bank account and default admin."""
    # Bank account
    if db.bank_account.count_documents({}) == 0:
        db.bank_account.insert_one({
            'total_balance': 1_000_000_000,  # ₹100 Crore
            'created_at': datetime.utcnow()
        })

    # Default admin
    if db.users.count_documents({'role': 'admin'}) == 0:
        try:
            db.users.insert_one({
                'account_number': 'CRXADMIN001',
                'name': 'Cradix Admin',
                'email': 'admin@cradix.com',
                'phone': '9999999999',
                'password_hash': hash_password('Admin@123'),
                'role': 'admin',
                'kyc_status': 'verified',
                'user_balance': 0,
                'profile': None,
                'created_at': datetime.utcnow()
            })
        except Exception:
            pass  # Admin may already exist

    # Indexes (safe to call multiple times)
    try:
        db.users.create_index('account_number', unique=True)
        db.users.create_index('email', unique=True)
    except Exception:
        pass  # Indexes may already exist


# ─── Helpers ─────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ─── Template Context ────────────────────────────────────────────────────────

@app.context_processor
def inject_globals():
    if 'account_number' in session:
        unread = get_unread_count(db, session['account_number'])
        return {'unread_count': unread}
    return {'unread_count': 0}


# ═══════════════════════════════════════════════════════════════════════════════
#   AUTH ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    if 'account_number' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('bank_dashboard'))
        return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        selected_role = request.form.get('role', 'user')

        user = db.users.find_one({
            '$or': [
                {'email': identifier},
                {'account_number': identifier}
            ]
        })

        if user and verify_password(password, user['password_hash']):
            # Validate role matches
            if user['role'] != selected_role:
                if selected_role == 'admin':
                    flash('This account does not have admin privileges.', 'danger')
                else:
                    flash('Admin accounts must login using the Admin role.', 'danger')
                return render_template('login.html')

            session['account_number'] = user['account_number']
            session['name'] = user['name']
            session['role'] = user['role']
            flash(f'Welcome back, {user["name"]}!', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('bank_dashboard'))
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        # Validation
        errors = []
        if not name or len(name) < 2:
            errors.append('Name must be at least 2 characters.')
        if not validate_email(email):
            errors.append('Invalid email format.')
        if not validate_phone(phone):
            errors.append('Invalid phone number. Must be 10 digits starting with 6-9.')
        pwd_valid, pwd_msg = validate_password(password)
        if not pwd_valid:
            errors.append(pwd_msg)
        if password != confirm:
            errors.append('Passwords do not match.')
        if db.users.find_one({'email': email}):
            errors.append('Email already registered.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html')

        account_number = generate_account_number()
        while db.users.find_one({'account_number': account_number}):
            account_number = generate_account_number()

        db.users.insert_one({
            'account_number': account_number,
            'name': name,
            'email': email,
            'phone': phone,
            'password_hash': hash_password(password),
            'role': 'user',
            'kyc_status': 'not_submitted',
            'user_balance': round(random.uniform(500, 4000), 2),
            'profile': None,
            'created_at': datetime.utcnow()
        })

        flash(f'Account created! Your account number is {account_number}. Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


# ─── FORGOT / RESET PASSWORD ────────────────────────────────────────────────

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()

        if not email:
            flash('Please enter your email address.', 'danger')
            return render_template('forgot_password.html')

        user = db.users.find_one({'email': email})

        if user:
            # Invalidate any existing tokens for this email
            db.password_resets.update_many(
                {'email': email, 'used': False},
                {'$set': {'used': True}}
            )

            token = secrets.token_urlsafe(32)
            db.password_resets.insert_one({
                'email': email,
                'token': token,
                'created_at': datetime.utcnow(),
                'used': False
            })

            # In production, send this link via email.
            # For demo, redirect directly to the reset page.
            flash('Password reset link generated! You have been redirected.', 'success')
            return redirect(url_for('reset_password', token=token))
        else:
            flash('No account found with that email address.', 'danger')

    return render_template('forgot_password.html')


@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    reset_req = db.password_resets.find_one({
        'token': token,
        'used': False
    })

    if not reset_req:
        flash('Invalid or expired reset link.', 'danger')
        return redirect(url_for('forgot_password'))

    # Token expires after 30 minutes
    if (datetime.utcnow() - reset_req['created_at']) > timedelta(minutes=30):
        db.password_resets.update_one(
            {'_id': reset_req['_id']},
            {'$set': {'used': True}}
        )
        flash('Reset link has expired. Please request a new one.', 'danger')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        pwd_valid, pwd_msg = validate_password(password)
        if not pwd_valid:
            flash(pwd_msg, 'danger')
            return render_template('reset_password.html', token=token)

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('reset_password.html', token=token)

        # Update password
        db.users.update_one(
            {'email': reset_req['email']},
            {'$set': {'password_hash': hash_password(password)}}
        )

        # Mark token as used
        db.password_resets.update_one(
            {'_id': reset_req['_id']},
            {'$set': {'used': True}}
        )

        flash('Password reset successfully! Please login with your new password.', 'success')
        return redirect(url_for('login'))

    return render_template('reset_password.html', token=token)


# ═══════════════════════════════════════════════════════════════════════════════
#   USER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/dashboard')
@login_required
def user_dashboard():
    user = db.users.find_one({'account_number': session['account_number']})
    if not user:
        session.clear()
        return redirect(url_for('login'))

    loans = list(db.loan_applications.find(
        {'account_number': session['account_number']}
    ).sort('created_at', -1))

    transactions = list(db.transactions.find(
        {'account_number': session['account_number']}
    ).sort('timestamp', -1).limit(20))

    notifications = get_notifications(db, session['account_number'], 15)

    kyc = db.kyc_requests.find_one(
        {'account_number': session['account_number']},
        sort=[('submitted_at', -1)]
    )

    return render_template(
        'user_dashboard.html',
        user=user, loans=loans, transactions=transactions,
        notifications=notifications, kyc=kyc
    )


@app.route('/profile')
@login_required
def profile():
    user = db.users.find_one({'account_number': session['account_number']})
    if not user:
        session.clear()
        return redirect(url_for('login'))

    # Get loan stats
    total_loans = db.loan_applications.count_documents({'account_number': session['account_number']})
    active_loan = db.loan_applications.find_one({
        'account_number': session['account_number'],
        'loan_details.status': {'$in': ['active', 'overdue']}
    })
    total_txns = db.transactions.count_documents({'account_number': session['account_number']})

    return render_template('profile.html', user=user, total_loans=total_loans,
                           active_loan=active_loan, total_txns=total_txns)


@app.route('/profile/update', methods=['POST'])
@login_required
def profile_update():
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()

    if not name or len(name) < 2:
        flash('Name must be at least 2 characters.', 'danger')
        return redirect(url_for('profile'))

    if not phone or not phone.isdigit() or len(phone) != 10:
        flash('Phone must be a valid 10-digit number.', 'danger')
        return redirect(url_for('profile'))

    db.users.update_one(
        {'account_number': session['account_number']},
        {'$set': {'name': name, 'phone': phone}}
    )
    session['name'] = name
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('profile'))


# ─── KYC ─────────────────────────────────────────────────────────────────────

@app.route('/kyc/submit', methods=['POST'])
@login_required
def kyc_submit():
    user = db.users.find_one({'account_number': session['account_number']})
    if user.get('kyc_status') == 'verified':
        flash('KYC already verified.', 'info')
        return redirect(url_for('user_dashboard'))

    file = request.files.get('kyc_photo')
    if not file or not allowed_file(file.filename):
        flash('Please upload a valid image (JPG, PNG, WEBP).', 'danger')
        return redirect(url_for('user_dashboard'))

    filename = secure_filename(
        f"{session['account_number']}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        f".{file.filename.rsplit('.', 1)[1].lower()}"
    )
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    db.kyc_requests.insert_one({
        'account_number': session['account_number'],
        'photo': filename,
        'status': 'pending',
        'remarks': '',
        'submitted_at': datetime.utcnow()
    })

    db.users.update_one(
        {'account_number': session['account_number']},
        {'$set': {'kyc_status': 'pending', 'profile': filename}}
    )

    create_notification(
        db, session['account_number'],
        'Your KYC application has been submitted and is under review.',
        'info'
    )

    flash('KYC submitted successfully! Awaiting approval.', 'success')
    return redirect(url_for('user_dashboard'))


# ─── LOAN APPLICATION ────────────────────────────────────────────────────────

@app.route('/loan/apply', methods=['POST'])
@login_required
def loan_apply():
    user = db.users.find_one({'account_number': session['account_number']})

    if user.get('kyc_status') != 'verified':
        flash('KYC verification required before applying for a loan.', 'warning')
        return redirect(url_for('user_dashboard'))

    # Check for existing active/approved/pending loans
    existing = db.loan_applications.find_one({
        'account_number': session['account_number'],
        'loan_details.status': {'$in': ['pending_review', 'approved', 'active', 'overdue']}
    })
    if existing:
        flash('You already have a pending or active loan. Please wait or close it first.', 'warning')
        return redirect(url_for('user_dashboard'))

    form_data = {
        'age': request.form.get('age', '0'),
        'gender': request.form.get('gender', ''),
        'owns_car': request.form.get('owns_car', ''),
        'owns_house': request.form.get('owns_house', ''),
        'no_of_children': request.form.get('no_of_children', '0'),
        'net_yearly_income': request.form.get('net_yearly_income', '0'),
        'no_of_days_employed': request.form.get('no_of_days_employed', '0'),
        'occupation_type': request.form.get('occupation_type', ''),
        'total_family_members': request.form.get('total_family_members', '1'),
        'migrant_worker': request.form.get('migrant_worker', '0'),
        'yearly_debt_payments': request.form.get('yearly_debt_payments', '0'),
        'credit_limit': request.form.get('credit_limit', '0'),
        'credit_limit_used_pct': request.form.get('credit_limit_used_pct', '0'),
        'credit_score': request.form.get('credit_score', '0'),
        'prev_defaults': request.form.get('prev_defaults', '0'),
        'default_in_last_6months': request.form.get('default_in_last_6months', '0'),
        'loan_amount': request.form.get('loan_amount', '0'),
        'tenure_months': request.form.get('tenure_months', '0'),
    }

    is_valid, errors = validate_inputs(form_data)
    if not is_valid:
        for e in errors:
            flash(e, 'danger')
        return redirect(url_for('user_dashboard'))

    try:
        input_df = create_input_dataframe(form_data)
        result = predict(input_df)
    except Exception as ex:
        flash(f'An error occurred during assessment. Please try again.', 'danger')
        return redirect(url_for('user_dashboard'))

    loan_amount = float(form_data['loan_amount'])
    tenure_months = int(form_data['tenure_months'])
    emi = calculate_emi(loan_amount, ANNUAL_INTEREST_RATE, tenure_months)
    total_payable = calculate_total_payable(emi, tenure_months)

    # Model recommendation (NOT final decision)
    model_recommendation = 'approve' if result['status'] == 'approved' else 'reject'

    loan_doc = {
        'account_number': session['account_number'],
        'inputs': form_data,
        'model_prediction': {
            'recommendation': model_recommendation,
            'probability': result.get('probability', 0),
            'message': result.get('message', ''),
            'explanation': result.get('explanation', ''),
            'top_features': result.get('top_features', []),
        },
        'bank_decision': {
            'status': None,
            'remark': '',
            'decided_by': '',
            'decided_at': None
        },
        'loan_details': {
            'loan_amount': loan_amount,
            'tenure_months': tenure_months,
            'interest_rate': ANNUAL_INTEREST_RATE,
            'emi_amount': emi,
            'total_payable': total_payable,
            'remaining_amount': total_payable,
            'emis_paid': 0,
            'status': 'pending_review',
            'next_emi_date': None,
            'disbursed_at': None,
        },
        'created_at': datetime.utcnow()
    }
    db.loan_applications.insert_one(loan_doc)

    create_notification(
        db, session['account_number'],
        f'Your loan application for ₹{loan_amount:,.2f} has been submitted. '
        f'The model recommends: {model_recommendation.upper()}. '
        f'Final decision will be made by the bank.',
        'info'
    )
    flash('Loan application submitted! Awaiting bank review.', 'success')

    return redirect(url_for('user_dashboard'))


# ─── LOAN PAYMENTS ───────────────────────────────────────────────────────────

@app.route('/loan/pay-emi', methods=['POST'])
@login_required
def loan_pay_emi():
    loan_id = request.form.get('loan_id')
    if not loan_id:
        flash('Invalid loan.', 'danger')
        return redirect(url_for('user_dashboard'))

    loan = db.loan_applications.find_one({
        '_id': ObjectId(loan_id),
        'account_number': session['account_number'],
        'loan_details.status': {'$in': ['active', 'overdue']}
    })

    if not loan:
        flash('No active loan found.', 'warning')
        return redirect(url_for('user_dashboard'))

    ld = loan['loan_details']
    emi = ld['emi_amount']
    remaining = ld.get('remaining_amount', 0)
    actual_emi = min(emi, remaining)

    success = deduct_emi(db, session['account_number'], actual_emi, loan['_id'])
    if success:
        new_paid = ld.get('emis_paid', 0) + 1
        new_remaining = max(0, remaining - actual_emi)
        new_status = 'closed' if (new_paid >= ld['tenure_months'] or new_remaining <= 0) else 'active'
        next_date = get_next_emi_date()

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
                db, session['account_number'],
                f'EMI of ₹{actual_emi:,.2f} paid. Loan fully closed!', 'success'
            )
            flash('Loan fully repaid! Congratulations!', 'success')
        else:
            create_notification(
                db, session['account_number'],
                f'EMI of ₹{actual_emi:,.2f} paid. ({new_paid}/{ld["tenure_months"]})', 'success'
            )
            flash(f'EMI of ₹{actual_emi:,.2f} paid successfully.', 'success')
    else:
        flash('Insufficient balance. Please add funds and try again.', 'danger')

    return redirect(url_for('user_dashboard'))


@app.route('/loan/pay-full', methods=['POST'])
@login_required
def loan_pay_full():
    loan_id = request.form.get('loan_id')
    if not loan_id:
        flash('Invalid loan.', 'danger')
        return redirect(url_for('user_dashboard'))

    loan = db.loan_applications.find_one({
        '_id': ObjectId(loan_id),
        'account_number': session['account_number'],
        'loan_details.status': {'$in': ['active', 'overdue']}
    })

    if not loan:
        flash('No active loan found.', 'warning')
        return redirect(url_for('user_dashboard'))

    remaining = loan['loan_details'].get('remaining_amount', 0)
    success, msg = pay_full_loan(
        db, session['account_number'], remaining, loan['_id']
    )

    if success:
        db.loan_applications.update_one(
            {'_id': loan['_id']},
            {'$set': {
                'loan_details.remaining_amount': 0,
                'loan_details.status': 'closed',
                'loan_details.emis_paid': loan['loan_details']['tenure_months']
            }}
        )
        create_notification(
            db, session['account_number'],
            f'Full loan repayment of ₹{remaining:,.2f} completed. Loan closed!',
            'success'
        )
        flash('Full loan repaid! Loan closed.', 'success')
    else:
        flash(msg, 'danger')

    return redirect(url_for('user_dashboard'))


# ─── MONEY TRANSFER ──────────────────────────────────────────────────────────

@app.route('/transfer', methods=['POST'])
@login_required
def transfer():
    receiver_acc = request.form.get('receiver_account', '').strip().upper()
    amount_str = request.form.get('amount', '0')
    note = request.form.get('note', '').strip()[:100]  # Max 100 chars

    # Validation
    if not receiver_acc:
        flash('Please enter recipient account number.', 'danger')
        return redirect(url_for('user_dashboard'))

    try:
        amount = round(float(amount_str), 2)
    except (ValueError, TypeError):
        flash('Invalid amount.', 'danger')
        return redirect(url_for('user_dashboard'))

    if amount < 1:
        flash('Minimum transfer amount is ₹1.', 'danger')
        return redirect(url_for('user_dashboard'))

    if amount > 10_000_000:  # ₹1 Crore limit
        flash('Maximum transfer amount is ₹1,00,00,000.', 'danger')
        return redirect(url_for('user_dashboard'))

    success, result = transfer_money(
        db, session['account_number'], receiver_acc, amount, note
    )

    if success:
        receiver_name = result
        create_notification(
            db, session['account_number'],
            f'₹{amount:,.2f} sent to {receiver_name} ({receiver_acc}).', 'success'
        )
        create_notification(
            db, receiver_acc,
            f'₹{amount:,.2f} received from {session.get("name", "User")} ({session["account_number"]}).', 'success'
        )
        flash(f'₹{amount:,.2f} sent successfully to {receiver_name}!', 'success')
    else:
        flash(result, 'danger')

    return redirect(url_for('user_dashboard'))


# ─── NOTIFICATIONS API ───────────────────────────────────────────────────────

@app.route('/notifications/mark-read', methods=['POST'])
@login_required
def mark_notifications_read():
    mark_all_read(db, session['account_number'])
    return jsonify({'status': 'ok'})


# ═══════════════════════════════════════════════════════════════════════════════
#   ADMIN / BANK DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/admin/dashboard')
@admin_required
def bank_dashboard():
    bank = db.bank_account.find_one()
    pending_kyc = list(db.kyc_requests.find({'status': 'pending'}).sort('submitted_at', -1))
    pending_review = list(db.loan_applications.find(
        {'loan_details.status': 'pending_review'}
    ).sort('created_at', -1))
    approved_loans = list(db.loan_applications.find(
        {'loan_details.status': 'approved'}
    ).sort('created_at', -1))
    all_loans = list(db.loan_applications.find().sort('created_at', -1).limit(50))
    recent_txns = list(db.transactions.find().sort('timestamp', -1).limit(30))

    # Enrich with user names
    for kyc in pending_kyc:
        u = db.users.find_one({'account_number': kyc['account_number']})
        kyc['user_name'] = u['name'] if u else 'Unknown'

    for loan in pending_review + approved_loans + all_loans:
        u = db.users.find_one({'account_number': loan['account_number']})
        loan['user_name'] = u['name'] if u else 'Unknown'

    # ── Analytics Data ────────────────────────────────────────────
    import json as _json
    from collections import defaultdict

    # 1. Loan status distribution
    status_counts = {}
    status_amounts = {}
    for loan in all_loans:
        st = loan.get('loan_details', {}).get('status', 'unknown')
        status_counts[st] = status_counts.get(st, 0) + 1
        amt = float(loan.get('loan_details', {}).get('loan_amount', 0))
        status_amounts[st] = round(status_amounts.get(st, 0) + amt, 2)

    # 2. Model vs Bank decision comparison
    model_approve_bank_approve = 0
    model_approve_bank_reject = 0
    model_reject_bank_approve = 0
    model_reject_bank_reject = 0
    for loan in all_loans:
        mp = loan.get('model_prediction', {})
        bd = loan.get('bank_decision', {})
        m_rec = mp.get('recommendation', '')
        b_dec = bd.get('status', '')
        if not b_dec:
            continue
        if m_rec == 'approve' and b_dec == 'approved':
            model_approve_bank_approve += 1
        elif m_rec == 'approve' and b_dec == 'rejected':
            model_approve_bank_reject += 1
        elif m_rec == 'reject' and b_dec == 'approved':
            model_reject_bank_approve += 1
        elif m_rec == 'reject' and b_dec == 'rejected':
            model_reject_bank_reject += 1

    decision_matrix = {
        'model_approve_bank_approve': model_approve_bank_approve,
        'model_approve_bank_reject': model_approve_bank_reject,
        'model_reject_bank_approve': model_reject_bank_approve,
        'model_reject_bank_reject': model_reject_bank_reject,
    }

    # 3. Risk score (default probability) distribution
    risk_buckets = {'0-20%': 0, '20-40%': 0, '40-60%': 0, '60-80%': 0, '80-100%': 0}
    risk_scores = []
    for loan in all_loans:
        prob = float(loan.get('model_prediction', {}).get('probability', 0))
        risk_scores.append(prob)
        pct = prob * 100
        if pct < 20:
            risk_buckets['0-20%'] += 1
        elif pct < 40:
            risk_buckets['20-40%'] += 1
        elif pct < 60:
            risk_buckets['40-60%'] += 1
        elif pct < 80:
            risk_buckets['60-80%'] += 1
        else:
            risk_buckets['80-100%'] += 1

    avg_risk = round((sum(risk_scores) / len(risk_scores) * 100), 1) if risk_scores else 0

    # 4. Transaction type breakdown
    all_txns_for_chart = list(db.transactions.find())
    txn_type_counts = {}
    txn_type_amounts = {}
    for txn in all_txns_for_chart:
        t = txn.get('type', 'other')
        txn_type_counts[t] = txn_type_counts.get(t, 0) + 1
        txn_type_amounts[t] = round(txn_type_amounts.get(t, 0) + float(txn.get('amount', 0)), 2)

    # 5. Total users & KYC stats
    total_users = db.users.count_documents({'role': 'user'})
    verified_kyc = db.users.count_documents({'role': 'user', 'kyc_status': 'verified'})
    total_disbursed = round(sum(
        float(l.get('loan_details', {}).get('loan_amount', 0))
        for l in all_loans
        if l.get('loan_details', {}).get('status') in ['active', 'overdue', 'closed']
    ), 2)
    total_recovered = round(sum(
        float(t.get('amount', 0))
        for t in all_txns_for_chart
        if t.get('type') in ['emi_payment', 'loan_closure']
    ), 2)

    # 6. Approval rate & model accuracy
    decided_loans = [l for l in all_loans if l.get('bank_decision', {}).get('status')]
    total_decided = len(decided_loans)
    bank_approved = sum(1 for l in decided_loans if l['bank_decision']['status'] == 'approved')
    bank_rejected = total_decided - bank_approved
    approval_rate = round((bank_approved / total_decided * 100), 1) if total_decided > 0 else 0

    # Model-Bank agreement (confusion matrix accuracy)
    model_agree = model_approve_bank_approve + model_reject_bank_reject
    model_accuracy = round((model_agree / total_decided * 100), 1) if total_decided > 0 else 0

    # 7. Monthly loan pipeline trends (last 6 months)
    monthly_labels = []
    monthly_applied = []
    monthly_approved = []
    monthly_rejected = []
    now = datetime.utcnow()
    for i in range(5, -1, -1):
        month_start = (now.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        if i > 0:
            month_end = (now.replace(day=1) - timedelta(days=(i-1)*30)).replace(day=1)
        else:
            month_end = now + timedelta(days=1)
        label = month_start.strftime('%b %Y')
        monthly_labels.append(label)
        apps = [l for l in all_loans if month_start <= l.get('created_at', now) < month_end]
        monthly_applied.append(len(apps))
        monthly_approved.append(sum(1 for l in apps
            if l.get('bank_decision', {}).get('status') == 'approved'))
        monthly_rejected.append(sum(1 for l in apps
            if l.get('bank_decision', {}).get('status') == 'rejected'))

    monthly_trends = {
        'labels': monthly_labels,
        'applied': monthly_applied,
        'approved': monthly_approved,
        'rejected': monthly_rejected,
    }

    # 8. Feature importance (aggregated from top_features across all loans)
    feature_freq = defaultdict(int)
    for loan in all_loans:
        for f in loan.get('model_prediction', {}).get('top_features', []):
            feature_freq[f] += 1
    # Sort by frequency descending, take top 8
    sorted_features = sorted(feature_freq.items(), key=lambda x: x[1], reverse=True)[:8]
    feature_importance = {
        'labels': [f[0].replace('_', ' ').title() for f in sorted_features],
        'values': [f[1] for f in sorted_features],
    }

    # 9. Loan amount distribution buckets
    loan_amt_buckets = {'< ₹50K': 0, '₹50K-1L': 0, '₹1L-3L': 0, '₹3L-5L': 0, '> ₹5L': 0}
    for loan in all_loans:
        amt = float(loan.get('loan_details', {}).get('loan_amount', 0))
        if amt < 50000:
            loan_amt_buckets['< ₹50K'] += 1
        elif amt < 100000:
            loan_amt_buckets['₹50K-1L'] += 1
        elif amt < 300000:
            loan_amt_buckets['₹1L-3L'] += 1
        elif amt < 500000:
            loan_amt_buckets['₹3L-5L'] += 1
        else:
            loan_amt_buckets['> ₹5L'] += 1

    # 10. Transaction volume timeline (last 30 days, grouped by day)
    txn_daily = defaultdict(float)
    for txn in all_txns_for_chart:
        ts = txn.get('timestamp', now)
        if isinstance(ts, datetime) and (now - ts).days <= 30:
            day_label = ts.strftime('%d %b')
            txn_daily[day_label] = round(txn_daily[day_label] + float(txn.get('amount', 0)), 2)
    # Sort by date
    txn_timeline = dict(sorted(txn_daily.items(),
        key=lambda x: datetime.strptime(x[0] + f' {now.year}', '%d %b %Y')))

    # 11. Recovery ratio
    recovery_ratio = round((total_recovered / total_disbursed * 100), 1) if total_disbursed > 0 else 0

    # 12. Avg loan amount
    all_loan_amounts = [float(l.get('loan_details', {}).get('loan_amount', 0)) for l in all_loans]
    avg_loan_amount = round(sum(all_loan_amounts) / len(all_loan_amounts), 2) if all_loan_amounts else 0

    # 13. Total active exposure
    active_exposure = round(sum(
        float(l.get('loan_details', {}).get('remaining_amount', 0))
        for l in all_loans
        if l.get('loan_details', {}).get('status') in ['active', 'overdue']
    ), 2)

    analytics = {
        'status_counts': _json.dumps(status_counts),
        'status_amounts': _json.dumps(status_amounts),
        'decision_matrix': _json.dumps(decision_matrix),
        'risk_buckets': _json.dumps(risk_buckets),
        'txn_type_counts': _json.dumps(txn_type_counts),
        'txn_type_amounts': _json.dumps(txn_type_amounts),
        'monthly_trends': _json.dumps(monthly_trends),
        'feature_importance': _json.dumps(feature_importance),
        'loan_amt_buckets': _json.dumps(loan_amt_buckets),
        'txn_timeline': _json.dumps(txn_timeline),
        'total_users': total_users,
        'verified_kyc': verified_kyc,
        'total_disbursed': total_disbursed,
        'total_recovered': total_recovered,
        'approval_rate': approval_rate,
        'model_accuracy': model_accuracy,
        'avg_risk': avg_risk,
        'recovery_ratio': recovery_ratio,
        'avg_loan_amount': avg_loan_amount,
        'active_exposure': active_exposure,
        'total_decided': total_decided,
        'bank_approved': bank_approved,
        'bank_rejected': bank_rejected,
        'total_loans': len(all_loans),
        'total_transactions': len(all_txns_for_chart),
    }

    return render_template(
        'bank_dashboard.html',
        bank=bank, pending_kyc=pending_kyc,
        pending_review=pending_review,
        approved_loans=approved_loans, all_loans=all_loans,
        recent_txns=recent_txns, analytics=analytics
    )


@app.route('/admin/kyc/approve', methods=['POST'])
@admin_required
def admin_kyc_approve():
    kyc_id = request.form.get('kyc_id')
    if not kyc_id:
        flash('Invalid KYC request.', 'danger')
        return redirect(url_for('bank_dashboard'))

    kyc = db.kyc_requests.find_one({'_id': ObjectId(kyc_id)})
    if not kyc:
        flash('KYC request not found.', 'danger')
        return redirect(url_for('bank_dashboard'))

    db.kyc_requests.update_one(
        {'_id': ObjectId(kyc_id)},
        {'$set': {'status': 'verified', 'remarks': 'Approved by admin'}}
    )
    db.users.update_one(
        {'account_number': kyc['account_number']},
        {'$set': {'kyc_status': 'verified'}}
    )
    create_notification(
        db, kyc['account_number'],
        'Your KYC has been verified. You can now apply for loans.',
        'success'
    )
    flash('KYC approved.', 'success')
    return redirect(url_for('bank_dashboard'))


@app.route('/admin/kyc/reject', methods=['POST'])
@admin_required
def admin_kyc_reject():
    kyc_id = request.form.get('kyc_id')
    remarks = request.form.get('remarks', 'Rejected by admin')

    if not kyc_id:
        flash('Invalid KYC request.', 'danger')
        return redirect(url_for('bank_dashboard'))

    kyc = db.kyc_requests.find_one({'_id': ObjectId(kyc_id)})
    if not kyc:
        flash('KYC request not found.', 'danger')
        return redirect(url_for('bank_dashboard'))

    db.kyc_requests.update_one(
        {'_id': ObjectId(kyc_id)},
        {'$set': {'status': 'rejected', 'remarks': remarks}}
    )
    db.users.update_one(
        {'account_number': kyc['account_number']},
        {'$set': {'kyc_status': 'not_submitted'}}
    )
    create_notification(
        db, kyc['account_number'],
        f'Your KYC was rejected: {remarks}. Please resubmit.',
        'danger'
    )
    flash('KYC rejected.', 'warning')
    return redirect(url_for('bank_dashboard'))


@app.route('/admin/loan/approve', methods=['POST'])
@admin_required
def admin_loan_approve():
    loan_id = request.form.get('loan_id')
    remark = request.form.get('remark', '').strip()

    if not loan_id:
        flash('Invalid loan.', 'danger')
        return redirect(url_for('bank_dashboard'))

    if not remark:
        remark = 'Approved by bank.'

    loan = db.loan_applications.find_one({
        '_id': ObjectId(loan_id),
        'loan_details.status': 'pending_review'
    })

    if not loan:
        flash('Loan not found or not pending review.', 'danger')
        return redirect(url_for('bank_dashboard'))

    db.loan_applications.update_one(
        {'_id': loan['_id']},
        {'$set': {
            'loan_details.status': 'approved',
            'bank_decision.status': 'approved',
            'bank_decision.remark': remark,
            'bank_decision.decided_by': session['account_number'],
            'bank_decision.decided_at': datetime.utcnow()
        }}
    )

    ld = loan['loan_details']
    create_notification(
        db, loan['account_number'],
        f'Your loan of ₹{ld["loan_amount"]:,.2f} has been APPROVED by the bank. '
        f'Remark: {remark}. EMI: ₹{ld["emi_amount"]:,.2f}/month. Awaiting disbursement.',
        'success'
    )
    flash(f'Loan approved for {loan["account_number"]}.', 'success')
    return redirect(url_for('bank_dashboard'))


@app.route('/admin/loan/reject', methods=['POST'])
@admin_required
def admin_loan_reject():
    loan_id = request.form.get('loan_id')
    remark = request.form.get('remark', '').strip()

    if not loan_id:
        flash('Invalid loan.', 'danger')
        return redirect(url_for('bank_dashboard'))

    if not remark:
        remark = 'Rejected by bank.'

    loan = db.loan_applications.find_one({
        '_id': ObjectId(loan_id),
        'loan_details.status': 'pending_review'
    })

    if not loan:
        flash('Loan not found or not pending review.', 'danger')
        return redirect(url_for('bank_dashboard'))

    db.loan_applications.update_one(
        {'_id': loan['_id']},
        {'$set': {
            'loan_details.status': 'rejected',
            'bank_decision.status': 'rejected',
            'bank_decision.remark': remark,
            'bank_decision.decided_by': session['account_number'],
            'bank_decision.decided_at': datetime.utcnow()
        }}
    )

    create_notification(
        db, loan['account_number'],
        f'Your loan of ₹{loan["loan_details"]["loan_amount"]:,.2f} has been REJECTED by the bank. '
        f'Remark: {remark}.',
        'danger'
    )
    flash(f'Loan rejected for {loan["account_number"]}.', 'warning')
    return redirect(url_for('bank_dashboard'))


@app.route('/admin/loan/disburse', methods=['POST'])
@admin_required
def admin_loan_disburse():
    loan_id = request.form.get('loan_id')
    if not loan_id:
        flash('Invalid loan.', 'danger')
        return redirect(url_for('bank_dashboard'))

    loan = db.loan_applications.find_one({
        '_id': ObjectId(loan_id),
        'loan_details.status': 'approved'
    })

    if not loan:
        flash('Loan not found or not in approved state.', 'danger')
        return redirect(url_for('bank_dashboard'))

    loan_amount = loan['loan_details']['loan_amount']
    success, msg = disburse_loan(db, loan['account_number'], loan_amount)

    if success:
        next_emi = get_next_emi_date()
        db.loan_applications.update_one(
            {'_id': loan['_id']},
            {'$set': {
                'loan_details.status': 'active',
                'loan_details.next_emi_date': next_emi,
                'loan_details.disbursed_at': datetime.utcnow()
            }}
        )
        create_notification(
            db, loan['account_number'],
            f'₹{loan_amount:,.2f} has been credited to your account. '
            f'Your first EMI is due on {next_emi.strftime("%d %B %Y")}.',
            'success'
        )
        flash(f'Loan of ₹{loan_amount:,.2f} disbursed to {loan["account_number"]}.', 'success')
    else:
        flash(msg, 'danger')

    return redirect(url_for('bank_dashboard'))


# ═══════════════════════════════════════════════════════════════════════════════
#   START
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    init_db()

    # Pre-load ML model
    try:
        load_model()
        print("[OK] ML model loaded successfully")
    except Exception as e:
        print(f"[WARN] Model loading failed: {e}")

    # EMI scheduler (background)
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from utils.scheduler_utils import check_emi_payments
        scheduler = BackgroundScheduler()
        scheduler.add_job(
            check_emi_payments, 'interval', hours=24,
            args=[app, db], id='emi_checker',
            replace_existing=True
        )
        scheduler.start()
        print("[OK] EMI scheduler started")
    except Exception as e:
        print(f"[WARN] Scheduler not started: {e}")

    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
