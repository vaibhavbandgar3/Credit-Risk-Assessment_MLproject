"""
Cradix - ML Model Utilities
Model loading, feature engineering, prediction, and SHAP explanations
"""

import joblib
import pandas as pd
import numpy as np
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, 'model', 'model.pkl')
PREPROCESSOR_PATH = os.path.join(BASE_DIR, 'model', 'preprocessor.pkl')

_model = None
_preprocessor = None


def load_model():
    """Load model and preprocessor from disk."""
    global _model, _preprocessor
    _model = joblib.load(MODEL_PATH)
    _preprocessor = joblib.load(PREPROCESSOR_PATH)
    return _model, _preprocessor


def get_model():
    """Get loaded model (lazy load)."""
    global _model, _preprocessor
    if _model is None:
        load_model()
    return _model, _preprocessor


def validate_inputs(data):
    """Validate loan application inputs. Returns (is_valid, error_message)."""
    errors = []

    try:
        age = int(data.get('age', 0))
        if age < 18 or age > 100:
            errors.append("Age must be between 18 and 100.")
    except (ValueError, TypeError):
        errors.append("Invalid age value.")

    try:
        credit_score = float(data.get('credit_score', 0))
        if credit_score < 300 or credit_score > 900:
            errors.append("Credit score must be between 300 and 900.")
    except (ValueError, TypeError):
        errors.append("Invalid credit score.")

    try:
        usage = int(data.get('credit_limit_used_pct', 0))
        if usage < 0 or usage > 100:
            errors.append("Credit usage must be between 0% and 100%.")
    except (ValueError, TypeError):
        errors.append("Invalid credit usage value.")

    numeric_fields = [
        ('net_yearly_income', 'Annual Income'),
        ('yearly_debt_payments', 'Annual Debt Payments'),
        ('credit_limit', 'Credit Limit'),
        ('no_of_children', 'Number of Children'),
        ('total_family_members', 'Total Family Members'),
        ('no_of_days_employed', 'Days Employed'),
    ]

    for field, label in numeric_fields:
        try:
            val = float(data.get(field, 0))
            if val < 0:
                errors.append(f"{label} cannot be negative.")
        except (ValueError, TypeError):
            errors.append(f"Invalid {label} value.")

    try:
        prev_def = int(data.get('prev_defaults', 0))
        if prev_def < 0:
            errors.append("Previous defaults cannot be negative.")
    except (ValueError, TypeError):
        errors.append("Invalid previous defaults value.")

    try:
        def_6m = int(data.get('default_in_last_6months', 0))
        if def_6m < 0:
            errors.append("Defaults in last 6 months cannot be negative.")
    except (ValueError, TypeError):
        errors.append("Invalid defaults in last 6 months.")

    if data.get('gender', '').lower() not in ['m', 'f']:
        errors.append("Gender must be M or F.")

    if data.get('owns_car', '').lower() not in ['y', 'n']:
        errors.append("Owns car must be Y or N.")

    if data.get('owns_house', '').lower() not in ['y', 'n']:
        errors.append("Owns house must be Y or N.")

    try:
        loan_amount = float(data.get('loan_amount', 0))
        if loan_amount <= 0:
            errors.append("Loan amount must be greater than zero.")
    except (ValueError, TypeError):
        errors.append("Invalid loan amount.")

    try:
        tenure = int(data.get('tenure_months', 0))
        if tenure < 3 or tenure > 360:
            errors.append("Loan tenure must be between 3 and 360 months.")
    except (ValueError, TypeError):
        errors.append("Invalid tenure.")

    if errors:
        return False, errors
    return True, []


def create_input_dataframe(data):
    """Create input DataFrame from form data with feature engineering."""
    df = pd.DataFrame([{
        'age': int(data['age']),
        'gender': str(data['gender']).lower().strip(),
        'owns_car': str(data['owns_car']).lower().strip(),
        'owns_house': str(data['owns_house']).lower().strip(),
        'no_of_children': float(data['no_of_children']),
        'net_yearly_income': float(data['net_yearly_income']),
        'no_of_days_employed': float(data['no_of_days_employed']),
        'occupation_type': str(data['occupation_type']).lower().strip(),
        'total_family_members': float(data['total_family_members']),
        'migrant_worker': float(data['migrant_worker']),
        'yearly_debt_payments': float(data['yearly_debt_payments']),
        'credit_limit': float(data['credit_limit']),
        'credit_limit_used(%)': int(data['credit_limit_used_pct']),
        'credit_score': float(data['credit_score']),
        'prev_defaults': int(data['prev_defaults']),
        'default_in_last_6months': int(data['default_in_last_6months']),
    }])

    # Feature engineering - handle division by zero
    income = df['net_yearly_income'].iloc[0]
    family = df['total_family_members'].iloc[0]

    df['debt_to_income'] = df['yearly_debt_payments'] / (income + 1) if income >= 0 else 0
    df['credit_utilization'] = df['credit_limit_used(%)'] / 100.0
    df['family_ratio'] = df['no_of_children'] / (family + 1) if family >= 0 else 0

    return df


def predict(input_df, threshold=0.62):
    """Run prediction and return result dict."""
    model, preprocessor = get_model()

    proba = model.predict_proba(input_df)[0][1]
    prediction = int(proba >= threshold)

    result = {
        'probability': round(float(proba), 4),
        'prediction': prediction,
        'status': 'rejected' if prediction == 1 else 'approved'
    }

    if prediction == 0:
        result['message'] = (
            'Based on your financial profile, your loan application '
            'meets our approval criteria.'
        )
    else:
        try:
            top_features = get_shap_explanation(input_df)
            result['top_features'] = top_features
            result['explanation'] = generate_explanation(top_features)
        except Exception:
            result['explanation'] = (
                'Your application does not meet our current lending criteria. '
                'Please review your financial profile and consider improving '
                'your credit score, reducing existing debt, or maintaining '
                'a consistent employment history before reapplying.'
            )

    return result


def get_shap_explanation(input_df):
    """Get top risk features using SHAP TreeExplainer."""
    model, preprocessor = get_model()

    try:
        import shap
        processed = preprocessor.transform(input_df)
        classifier = model.named_steps['classifier']
        explainer = shap.TreeExplainer(classifier)
        shap_values = explainer.shap_values(processed)

        # For binary classification: shap_values[1] is for class 1 (default)
        if isinstance(shap_values, list):
            vals = shap_values[1][0]
        else:
            vals = shap_values[0]

        feature_names = preprocessor.get_feature_names_out()
        indices = np.argsort(np.abs(vals))[::-1]

        top_features = [
            feature_names[j].split("__")[-1]
            for j in indices
            if "gender" not in feature_names[j].lower()
        ][:3]

        return top_features
    except Exception:
        # Fallback: use feature importances
        try:
            classifier = model.named_steps['classifier']
            feature_names = preprocessor.get_feature_names_out()
            importances = classifier.feature_importances_
            indices = np.argsort(importances)[::-1]
            top_features = [
                feature_names[j].split("__")[-1]
                for j in indices
                if "gender" not in feature_names[j].lower()
            ][:3]
            return top_features
        except Exception:
            return ['credit_score', 'prev_defaults', 'debt_to_income']


def generate_explanation(top_features):
    """Generate human-readable explanation from top risk features."""
    explanations = {
        'credit_score': 'Your credit score is below the required threshold for loan approval.',
        'credit_limit_used(%)': 'Your credit utilization rate is higher than recommended.',
        'credit_utilization': 'Your credit utilization ratio exceeds acceptable limits.',
        'prev_defaults': 'Previous payment defaults were found on your financial record.',
        'default_in_last_6months': 'Recent defaults within the last 6 months affect eligibility.',
        'net_yearly_income': 'Your annual income does not meet the minimum requirement for this loan.',
        'yearly_debt_payments': 'Your existing debt obligations are higher than recommended.',
        'debt_to_income': 'Your debt-to-income ratio exceeds our acceptable threshold.',
        'no_of_days_employed': 'Your employment duration is shorter than required.',
        'occupation_type_unknown': 'Incomplete employment information impacts the assessment.',
        'credit_limit': 'Your existing credit limit suggests limited credit history.',
        'migrant_worker': 'Employment stability factors affected your application.',
        'family_ratio': 'Family dependency ratio is a contributing factor.',
        'total_family_members': 'Total family dependents are a contributing factor.',
        'no_of_children': 'Number of dependents is a contributing factor.',
        'age': 'Age-related factors influenced the assessment.',
    }

    parts = []
    for f in top_features:
        clean_name = f.replace('num__', '').replace('cat__', '')
        msg = explanations.get(
            clean_name,
            f'{clean_name.replace("_", " ").title()} contributed to the assessment.'
        )
        parts.append(msg)

    if parts:
        return ' '.join(parts) + ' We recommend addressing these areas before reapplying.'
    return 'Your application did not meet our lending criteria at this time.'
