<div align="center">

# Explainable Credit Risk Assessment System Under Fairness and Regulatory Constraints

### *Cradix — Credit Decoded. Decisions Explained.*

A full-stack AI-powered banking platform that integrates machine learning credit risk prediction with SHAP-based explainability, fairness-aware feature filtering, and human-in-the-loop decision governance for regulatory-compliant loan processing.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=flat&logo=flask)](https://flask.palletsprojects.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-NoSQL-47A248?style=flat&logo=mongodb&logoColor=white)](https://mongodb.com)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.8-F7931E?style=flat&logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![SHAP](https://img.shields.io/badge/SHAP-0.50-purple?style=flat)](https://shap.readthedocs.io)

</div>

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Objectives](#objectives)
- [Installation & Setup](#installation--setup)
- [Usage Guide](#usage-guide)
- [System Architecture](#system-architecture)
- [ML Pipeline & Explainability](#ml-pipeline--explainability)
- [Fairness Constraints](#fairness-constraints)
- [Loan Decision Workflow](#loan-decision-workflow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Features](#features)
- [API Routes](#api-routes)
- [Model Training Details](#model-training-details)
- [Security Implementation](#security-implementation)
- [Key Design Decisions](#key-design-decisions)
- [Screenshots](#screenshots)

---

## Problem Statement

Automated credit risk models in financial institutions often operate as opaque black boxes, raising three critical challenges:

1. **Lack of Transparency** — Applicants receive no explanation for loan rejections, undermining trust and regulatory compliance.
2. **Fairness Concerns** — Models may encode biases from historical data, leading to discriminatory lending decisions on protected attributes like gender.
3. **Regulatory Risk** — Fully automated lending decisions violate regulatory frameworks that mandate human oversight and auditability in credit decisions.

Cradix addresses all three by coupling a trained ML classifier with SHAP-based post-hoc explanations, gender-exclusion fairness filters, and a mandatory human-in-the-loop review process — ensuring that AI serves as an advisory system, not an autonomous decision-maker.

---

## Objectives

- **Secure Full-Stack Loan Processing System** — A production-grade banking platform with user registration, KYC verification, loan lifecycle management, EMI processing, peer-to-peer transfers, and real-time notifications, all backed by atomic MongoDB operations.

- **ML Models Balancing Accuracy and Fairness** — A classification pipeline trained on credit default data using Logistic Regression, Decision Trees, Random Forest, and XGBoost, with fairness evaluation via Fairlearn metrics (selection rate, true positive rate parity across gender groups), and a calibrated decision threshold of 0.62 to optimize the precision-recall trade-off.

- **Explainability Mechanisms for Credit Decision Justification** — SHAP TreeExplainer generates per-applicant feature attributions for rejected applications, identifying the top 3 risk-driving factors (with gender explicitly excluded) and mapping them to human-readable justifications presented to both applicants and bank administrators.

- **Analysis of Accuracy–Fairness–Interpretability Trade-offs** — The admin dashboard surfaces a model vs. bank decision confusion matrix, approval rate metrics, risk score distributions, feature importance aggregations, and monthly pipeline trends — enabling continuous monitoring of where model recommendations align or diverge from human judgment.

---

## Installation & Setup

### Prerequisites

- Python 3.10+
- MongoDB Community Edition (running on `localhost:27017`)
- pip package manager

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/vaibhavbandgar3/Credit-Risk-Assessment.git
cd Credit-Risk-Assessment

# 2. Create and activate virtual environment (recommended)
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Ensure MongoDB is running
# Windows: net start MongoDB
# macOS:   brew services start mongodb-community
# Linux:   sudo systemctl start mongod

# 5. Initialize the database (creates bank account + admin user)
python reset_db.py

# 6. (Optional) Seed demo data for testing
python seed_demo.py

# 7. Start the application
python app.py
```

The application will be available at **http://127.0.0.1:5000**

### Default Credentials

| Role | Email | Password |
|---|---|---|
| Admin | `admin@cradix.com` | `Admin@123` |
| Demo User | `demo@cradix.com` | `Demo@123` |

> **Note:** The demo user is only available after running `seed_demo.py`. Select the appropriate role (User/Admin) on the login page toggle.

---

## Usage Guide

### As a New User

1. **Register** — Navigate to `/register`, enter name, email, phone, and a strong password (min 8 chars, 1 uppercase, 1 lowercase, 1 digit).
2. **Submit KYC** — Upload an identity photo from the dashboard overview tab.
3. **Wait for KYC Approval** — An admin must verify your KYC before loan applications are enabled.
4. **Apply for a Loan** — Fill in the 16-field loan application form. The AI model will analyze your profile and generate a risk recommendation.
5. **Track Your Application** — Monitor loan status in the "My Loans" tab. View the model's recommendation and bank's decision.
6. **Manage EMIs** — Once disbursed, pay monthly EMIs or prepay the full remaining amount.
7. **Transfer Money** — Use the "Send Money" tab for peer-to-peer transfers to other Cradix accounts.

### As a Bank Administrator

1. **Review KYC** — Approve or reject pending identity verifications with remarks.
2. **Review Loans** — Examine AI recommendations (probability score, SHAP explanations, top risk factors) and make the final lending decision with a written justification.
3. **Disburse Funds** — Release approved loan amounts to user accounts.
4. **Monitor Analytics** — Use the analytics dashboard to track loan pipeline health, model accuracy, risk distributions, and financial KPIs.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          CLIENT LAYER                               │
│  HTML5/CSS3 + Bootstrap 5.3 + JavaScript (ES6) + Chart.js          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │  Auth Pages   │  │ User Dashboard│  │  Admin/Bank Dashboard    │  │
│  │  (Login,      │  │ (Loans, P2P, │  │  (KYC Review, Loan       │  │
│  │   Register,   │  │  Txns, KYC,  │  │   Review, Disbursement,  │  │
│  │   Reset PWD)  │  │  Notifications│  │   Analytics, Charts)     │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                              │ HTTP
┌─────────────────────────────────────────────────────────────────────┐
│                        APPLICATION LAYER                            │
│                     Flask 3.1 (Jinja2 Templating)                  │
│                                                                     │
│  ┌────────────┐ ┌──────────────┐ ┌──────────────┐ ┌─────────────┐ │
│  │ Auth Utils  │ │ Model Utils  │ │ Transaction  │ │ Notification│ │
│  │ (PBKDF2,   │ │ (Prediction, │ │ Utils (EMI,  │ │ Utils       │ │
│  │  RBAC,     │ │  SHAP, Feature│ │  Atomic Ops, │ │ (Create,    │ │
│  │  Sessions) │ │  Engineering) │ │  P2P Transfer)│ │  Read, Mark)│ │
│  └────────────┘ └──────────────┘ └──────────────┘ └─────────────┘ │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ APScheduler — Background EMI auto-deduction (24h interval)   │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                              │ PyMongo
┌─────────────────────────────────────────────────────────────────────┐
│                          DATA LAYER                                 │
│                  MongoDB (credit_risk_db)                           │
│  Collections: users, bank_account, kyc_requests, loan_applications,│
│               transactions, notifications, password_resets          │
└─────────────────────────────────────────────────────────────────────┘
                              │ joblib
┌─────────────────────────────────────────────────────────────────────┐
│                         ML MODEL LAYER                              │
│  scikit-learn Pipeline (preprocessor + classifier)                 │
│  SHAP TreeExplainer for post-hoc feature attribution               │
│  Fairlearn metrics for bias auditing                                │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ML Pipeline & Explainability

### Training Pipeline (Jupyter Notebook)

The model training process is documented in `Manual Model/creditriskModel.ipynb`:

1. **Data Loading** — Training set (`train.csv`, ~4.6 MB) and test set (`test.csv`, ~1.1 MB) containing applicant financial profiles and binary default labels.

2. **Exploratory Data Analysis** — Distribution analysis, correlation studies, and class imbalance assessment using Matplotlib and Seaborn.

3. **Feature Engineering** — Three derived features enhance predictive power:
   | Engineered Feature | Formula | Rationale |
   |---|---|---|
   | `debt_to_income` | `yearly_debt_payments / (net_yearly_income + 1)` | Measures repayment burden relative to income |
   | `credit_utilization` | `credit_limit_used_pct / 100.0` | Normalized credit usage intensity |
   | `family_ratio` | `no_of_children / (total_family_members + 1)` | Dependency load indicator |

4. **Preprocessing** — `ColumnTransformer` with `StandardScaler` for numeric features and `OneHotEncoder` for categorical features (gender, car/house ownership, occupation type).

5. **Model Selection** — Four classifiers compared via cross-validation:
   - Logistic Regression
   - Decision Tree (with `GridSearchCV` hyperparameter tuning)
   - Random Forest
   - XGBoost

6. **Evaluation Metrics** — Accuracy, Precision, Recall, F1-Score, ROC-AUC, and Confusion Matrix.

7. **Fairness Audit** — Fairlearn `MetricFrame` evaluates selection rate and true positive rate parity across gender groups.

8. **Export** — Best-performing model pipeline serialized as `model.pkl` (~17.5 MB) and preprocessor as `preprocessor.pkl` using joblib.

### Inference Pipeline (Production)

```
User Input (16 fields)
       │
       ▼
┌─────────────────┐
│  Validation     │  validate_inputs(): range checks, type checks, format checks
│  (Server-side)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Feature        │  create_input_dataframe(): type casting + 3 engineered features
│  Engineering    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Prediction     │  predict_proba() → P(default) → threshold @ 0.62
│  (sklearn)      │  P ≥ 0.62 → "reject"  |  P < 0.62 → "approve"
└────────┬────────┘
         │
         ▼ (if rejected)
┌─────────────────┐
│  SHAP           │  TreeExplainer → SHAP values → top 3 features
│  Explanation    │  → gender excluded → human-readable messages
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Human Review   │  Admin sees recommendation + probability + explanation
│  (Bank Admin)   │  → Approve or Reject with mandatory written remark
└─────────────────┘
```

### Decision Threshold (0.62)

The system uses a **conservative threshold of 0.62** instead of the default 0.50. This design choice:
- Reduces false approvals (higher precision for the "approve" class)
- Ensures the model recommends approval only when default probability is sufficiently low
- Aligns with the principle that in lending, a false positive (approving a defaulter) is costlier than a false negative (rejecting a creditworthy applicant)

### SHAP Explanation Chain

The explainability module (`get_shap_explanation`) implements a three-tier fallback:

1. **Primary** — SHAP `TreeExplainer` computes per-feature Shapley values for class 1 (default), sorted by absolute magnitude.
2. **Fallback** — If SHAP fails, `feature_importances_` from the tree-based classifier is used.
3. **Default** — Hardcoded fallback: `['credit_score', 'prev_defaults', 'debt_to_income']`.

Top 3 risk features are mapped to 16 predefined human-readable explanations (e.g., *"Your credit score is below the required threshold for loan approval"*) via `generate_explanation()`.

---

## Fairness Constraints

The system enforces fairness at multiple levels:

| Layer | Mechanism | Implementation |
|-------|-----------|----------------|
| **Model Training** | Fairlearn MetricFrame | Selection rate and TPR parity evaluated across gender groups during training |
| **Feature Attribution** | Gender exclusion filter | `get_shap_explanation()` explicitly filters out any feature containing "gender" from SHAP-based top features |
| **Decision Authority** | Human-in-the-loop | The ML model is advisory only; a human bank administrator makes the final approve/reject decision with a documented remark |
| **Auditability** | Dual-record system | Both `model_prediction` and `bank_decision` are stored in every loan document, enabling post-hoc auditing of AI vs. human alignment |

---

## Loan Decision Workflow

```
 User Registration → KYC Submission → Admin KYC Review
                                            │
                               ┌────────────┴────────────┐
                               │                         │
                           Approved                   Rejected
                               │                    (Can resubmit)
                               ▼
                        Loan Application
                        (16 input fields)
                               │
                               ▼
                    ┌────────────────────┐
                    │  ML Model Predicts │
                    │  + SHAP Explains   │
                    └─────────┬──────────┘
                              │
                    Status: pending_review
                              │
                              ▼
                    ┌────────────────────┐
                    │  Admin Reviews     │
                    │  AI Recommendation │
                    │  + Risk Factors    │
                    └─────────┬──────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                Approved            Rejected
                    │                (Terminal)
                    ▼
               Disbursement
            (Bank → User balance)
                    │
                    ▼
              Status: active
                    │
            ┌───────┴───────┐
            │               │
      Monthly EMI      Full Prepayment
      (Manual/Auto)         │
            │               │
            ▼               ▼
       Status: closed ◄─────┘
```

**Loan Status Transitions:**
`pending_review` → `approved` → `active` → `closed`
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;↘ `rejected` &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;↘ `overdue` → (recoverable)

---

## Tech Stack

### Backend
| Technology | Version | Purpose |
|---|---|---|
| Python | 3.10+ | Core language |
| Flask | 3.1.3 | Web framework, routing, Jinja2 templating |
| PyMongo | 4.16.0 | MongoDB driver |
| Werkzeug | 3.1.5 | WSGI utilities, secure file uploads |
| APScheduler | 3.11.2 | Background task scheduling (EMI auto-deduction) |

### Machine Learning & Explainability
| Technology | Version | Purpose |
|---|---|---|
| scikit-learn | 1.8.0 | Model training, preprocessing pipeline |
| SHAP | 0.50.0 | Post-hoc feature attribution (TreeExplainer) |
| XGBoost | — | Candidate classifier (training phase) |
| Fairlearn | — | Fairness metric evaluation (training phase) |
| pandas | 3.0.0 | Data manipulation, feature engineering |
| NumPy | 2.3.0 | Numerical computation |
| joblib | 1.5.3 | Model serialization/deserialization |

### Frontend
| Technology | Version | Purpose |
|---|---|---|
| HTML5 / CSS3 | — | Structure and enterprise design system |
| JavaScript (ES6) | — | Interactivity, form validation, AJAX |
| Bootstrap | 5.3.3 | Responsive grid, component framework |
| Chart.js | — | Admin dashboard analytics visualizations |

### Database
| Technology | Purpose |
|---|---|
| MongoDB | NoSQL document store for all application data |

---

## Project Structure

```
Cradix/
│
├── app.py                          # Main Flask application (1155 lines)
│                                   # All routes, config, DB init, startup
│
├── requirements.txt                # Python dependencies (9 packages)
│
├── model/                          # Production ML model artifacts
│   ├── model.pkl                   # Trained sklearn Pipeline (~17.5 MB)
│   └── preprocessor.pkl            # ColumnTransformer for SHAP (~5 KB)
│
├── Manual Model/                   # Model training resources
│   ├── creditriskModel.ipynb       # Full training notebook (EDA → Export)
│   ├── train.csv                   # Training dataset (~4.6 MB)
│   ├── test.csv                    # Test dataset (~1.1 MB)
│   ├── model.pkl                   # Model copy (training output)
│   └── preprocessor.pkl            # Preprocessor copy
│
├── utils/                          # Backend utility modules
│   ├── __init__.py                 # Package initializer
│   ├── auth_utils.py               # PBKDF2 hashing, RBAC decorators,
│   │                               # account generation, validators
│   ├── model_utils.py              # Model loading, prediction, SHAP
│   │                               # explanations, feature engineering
│   ├── transaction_utils.py        # EMI calculation, atomic balance ops,
│   │                               # loan disbursement, P2P transfers
│   ├── notification_utils.py       # CRUD for notification system
│   └── scheduler_utils.py          # Background EMI auto-deduction job
│
├── templates/                      # Jinja2 HTML templates
│   ├── base.html                   # Base layout (Bootstrap + CSS/JS)
│   ├── login.html                  # Role-based login (User/Admin toggle)
│   ├── register.html               # User registration form
│   ├── forgot_password.html        # Password reset request
│   ├── reset_password.html         # Token-based password reset
│   ├── user_dashboard.html         # Multi-tab user dashboard (~33 KB)
│   ├── bank_dashboard.html         # Admin analytics dashboard (~47 KB)
│   └── profile.html                # User profile management
│
├── static/
│   ├── css/style.css               # Enterprise design system (1363 lines)
│   ├── js/app.js                   # Client-side JS (form validation,
│   │                               # tab persistence, AJAX, INR formatting)
│   └── uploads/                    # KYC photo storage
│
├── seed_demo.py                    # Demo data seeder (4 loans, txns, notifs)
├── reset_db.py                     # Full database reset + admin creation
├── fix_admin.py                    # Admin account repair utility
├── project_explanation.txt         # Detailed technical documentation
└── _imports.txt                    # Notebook import manifest
```

---

## Database Schema

**Database:** `credit_risk_db` (MongoDB)

| Collection | Purpose | Key Fields |
|---|---|---|
| `users` | User accounts (users + admins) | `account_number` (unique), `email` (unique), `name`, `phone`, `password_hash`, `role`, `kyc_status`, `user_balance`, `profile`, `created_at` |
| `bank_account` | Institutional bank balance (single document) | `total_balance`, `created_at` |
| `kyc_requests` | KYC identity verification submissions | `account_number`, `photo`, `status` (pending/verified/rejected), `remarks`, `submitted_at` |
| `loan_applications` | Complete loan records with AI + human decisions | `account_number`, `inputs` (16 fields), `model_prediction` {recommendation, probability, explanation, top_features}, `bank_decision` {status, remark, decided_by, decided_at}, `loan_details` {amount, tenure, rate, emi, remaining, status, ...} |
| `transactions` | All financial movements | `account_number`, `type` (loan_credit, emi_payment, loan_closure, transfer_out, transfer_in), `amount`, `description`, `timestamp` |
| `notifications` | User notification feed | `account_number`, `message`, `type` (info/success/warning/danger), `read`, `created_at` |
| `password_resets` | Secure password reset tokens | `email`, `token`, `created_at`, `used` (30-minute expiry) |

**Indexes:** `users.account_number` (unique), `users.email` (unique)

---

## Features

### User-Facing
- **Account Management** — Registration with auto-generated account numbers (CRX-XXXXXXXX), profile editing, and password reset via secure token (30-minute expiry)
- **KYC Verification** — Photo upload (JPG/PNG/WEBP, max 5 MB) with admin-gated approval workflow
- **Loan Application** — 16-field application form with real-time client-side validation and server-side range checking
- **AI Risk Assessment** — Instant ML-based credit risk score with SHAP-powered explanations for rejected applications
- **EMI Management** — Standard EMI formula (reducing balance method at 10.5% p.a.), manual monthly payments, or full prepayment option
- **Peer-to-Peer Transfers** — Atomic balance transfers between accounts (₹1 – ₹1 Crore) with dual transaction logging
- **Transaction History** — Complete audit trail of all financial movements
- **Real-Time Notifications** — Event-driven notification system with unread count badge and AJAX mark-as-read

### Admin-Facing
- **KYC Review Queue** — Pending KYC submissions with approve/reject actions and remarks
- **Loan Review Console** — Pending loan applications displayed with full AI prediction details (recommendation, probability, explanation, top risk features) alongside approve/reject controls with mandatory remark input
- **Loan Disbursement** — Approved loans queued for atomic fund transfer from bank to user account
- **Analytics Dashboard** — 13 chart-enabled metrics including:
  - Loan status distribution (count + amount)
  - Model vs. Bank decision confusion matrix
  - Risk score (default probability) distribution histogram
  - Feature importance frequency aggregation
  - Monthly loan pipeline trends (applied/approved/rejected)
  - Transaction type breakdown (count + volume)
  - Transaction volume timeline (30-day rolling)
  - Loan amount distribution buckets
  - Recovery ratio, approval rate, model-bank agreement %
  - Active exposure, average loan amount, total disbursed/recovered

### Background Automation
- **EMI Scheduler** — APScheduler runs every 24 hours, auto-deducting due EMIs from user balances. Insufficient balance triggers overdue status with user notification.

---

## API Routes

### Public Routes

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Redirect to appropriate dashboard |
| `/login` | GET/POST | Role-based authentication |
| `/register` | GET/POST | New user registration |
| `/logout` | GET | Session termination |
| `/forgot-password` | GET/POST | Password reset token generation |
| `/reset-password/<token>` | GET/POST | Token-based password reset |

### User Routes (`@login_required`)

| Endpoint | Method | Description |
|---|---|---|
| `/dashboard` | GET | User dashboard (loans, txns, notifications) |
| `/profile` | GET | User profile and statistics |
| `/profile/update` | POST | Update name and phone |
| `/kyc/submit` | POST | Upload KYC identity photo |
| `/loan/apply` | POST | Submit loan application (triggers ML prediction) |
| `/loan/pay-emi` | POST | Pay monthly EMI |
| `/loan/pay-full` | POST | Prepay full remaining loan amount |
| `/transfer` | POST | Peer-to-peer money transfer |
| `/notifications/mark-read` | POST | Mark all notifications as read (AJAX) |

### Admin Routes (`@admin_required`)

| Endpoint | Method | Description |
|---|---|---|
| `/admin/dashboard` | GET | Bank dashboard with analytics |
| `/admin/kyc/approve` | POST | Approve KYC submission |
| `/admin/kyc/reject` | POST | Reject KYC with remarks |
| `/admin/loan/approve` | POST | Approve loan with remark |
| `/admin/loan/reject` | POST | Reject loan with remark |
| `/admin/loan/disburse` | POST | Disburse approved loan funds |

---

## Model Training Details

### Input Features (16 fields)

| # | Feature | Type | Range/Values |
|---|---|---|---|
| 1 | `age` | Integer | 18–100 |
| 2 | `gender` | Categorical | M, F |
| 3 | `owns_car` | Categorical | Y, N |
| 4 | `owns_house` | Categorical | Y, N |
| 5 | `no_of_children` | Integer | ≥ 0 |
| 6 | `net_yearly_income` | Float | ≥ 0 (₹) |
| 7 | `no_of_days_employed` | Float | ≥ 0 |
| 8 | `occupation_type` | Categorical | Multiple categories |
| 9 | `total_family_members` | Integer | ≥ 1 |
| 10 | `migrant_worker` | Binary | 0, 1 |
| 11 | `yearly_debt_payments` | Float | ≥ 0 (₹) |
| 12 | `credit_limit` | Float | ≥ 0 (₹) |
| 13 | `credit_limit_used_pct` | Integer | 0–100 (%) |
| 14 | `credit_score` | Float | 300–900 |
| 15 | `prev_defaults` | Integer | ≥ 0 |
| 16 | `default_in_last_6months` | Integer | ≥ 0 |

### Engineered Features (3 derived)

| Feature | Formula |
|---|---|
| `debt_to_income` | `yearly_debt_payments / (net_yearly_income + 1)` |
| `credit_utilization` | `credit_limit_used_pct / 100.0` |
| `family_ratio` | `no_of_children / (total_family_members + 1)` |

### EMI Calculation

The system uses the **standard reducing balance EMI formula**:

```
EMI = [P × R × (1+R)^N] / [(1+R)^N – 1]

Where:
  P = Principal (loan amount)
  R = Monthly interest rate = 10.5% / 12 = 0.00875
  N = Tenure in months (3–360)
```

**Example:** ₹1,00,000 loan for 12 months → EMI ≈ ₹8,815.22 → Total payable ≈ ₹1,05,782.64

---

## Security Implementation

| Mechanism | Details |
|---|---|
| **Password Hashing** | PBKDF2-HMAC-SHA256 with random 16-byte salt, 100,000 iterations |
| **Session Security** | Flask signed cookies with cryptographically random secret key |
| **Role-Based Access Control** | `@login_required` and `@admin_required` decorators enforce route-level permissions |
| **Password Reset** | `secrets.token_urlsafe(32)` tokens with 30-minute expiry, single-use, old tokens invalidated |
| **Input Validation** | Server-side validation for all 16 loan fields, email regex, phone format (Indian 10-digit), password strength |
| **File Upload Security** | `secure_filename()` sanitization, extension whitelist (JPG/PNG/WEBP), 5 MB size limit |
| **Atomic Financial Operations** | MongoDB `$inc` with `$gte` guard prevents negative balances and race conditions |
| **Cross-role Isolation** | Login enforces role matching; users cannot access admin routes and vice versa |

---

## Key Design Decisions

### 1. AI as Advisor, Not Decision-Maker
The ML model produces a **recommendation**, but the final lending decision is made by a human administrator with a written remark. This design:
- Satisfies regulatory mandates requiring human oversight in lending
- Allows admins to override biased or incorrect model predictions
- Maintains full auditability with both AI and human decisions recorded

### 2. Conservative Decision Threshold (0.62)
A higher-than-default threshold reduces the false approval rate, prioritizing bank safety over approval volume. The bank retains control to override in both directions.

### 3. Gender Exclusion in Explanations
SHAP feature attributions explicitly exclude gender-related features from the top risk factors shown to applicants, preventing the system from surfacing potentially discriminatory reasoning — even if the model internally uses the feature for predictive accuracy.

### 4. Dual-Record Audit Trail
Every loan document stores both `model_prediction` (AI recommendation, probability, SHAP explanation) and `bank_decision` (human decision, remark, timestamp, deciding officer). This enables post-hoc analysis of model-human alignment and bias auditing.

### 5. Atomic Financial Integrity
All monetary operations use MongoDB's `$inc` operator with a `$gte` balance guard, ensuring that concurrent requests cannot drive any account below zero. Every financial movement is recorded as a transaction document for complete audit trail.

---

## Screenshots

> Application screenshots can be generated by running the system locally. The interface features an enterprise-grade design with a clean corporate color palette (`#0A2540` primary), Inter typography, and a structured dashboard layout with tabbed navigation, stat cards, data tables, and interactive modals.

---

<div align="center">

**Cradix** — *Credit Decoded. Decisions Explained.*

Built with Flask · MongoDB · scikit-learn · SHAP · Fairlearn

</div>
