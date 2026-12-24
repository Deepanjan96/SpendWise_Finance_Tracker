from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin
from datetime import date

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'login'

EXPENSE_CATEGORIES = ['Food', 'Travel', 'Bills', 'Entertainment', 'Shopping', 'Health', 'Other']
PAYMENT_MODES = ['UPI', 'Cash', 'Card', 'Net Banking']

CATEGORY_META = {
    'Food':          {'icon': 'bi-cup-hot-fill',     'bg': 'rgba(245, 158, 11, 0.14)', 'color': '#f59e0b'},
    'Travel':        {'icon': 'bi-train-front-fill', 'bg': 'rgba(14, 165, 233, 0.14)', 'color': '#0ea5e9'},
    'Bills':         {'icon': 'bi-lightning-fill',   'bg': 'rgba(139, 92, 246, 0.14)', 'color': '#8b5cf6'},
    'Entertainment': {'icon': 'bi-film',             'bg': 'rgba(236, 72, 153, 0.14)', 'color': '#ec4899'},
    'Shopping':      {'icon': 'bi-bag-fill',         'bg': 'rgba(99, 102, 241, 0.14)', 'color': '#6366f1'},
    'Health':        {'icon': 'bi-heart-pulse-fill', 'bg': 'rgba(244, 63, 94, 0.14)',  'color': '#f43f5e'},
    'Other':         {'icon': 'bi-grid-fill',        'bg': 'rgba(148, 163, 184, 0.16)','color': '#94a3b8'},
    'Income':        {'icon': 'bi-arrow-down-left',  'bg': 'rgba(16, 185, 129, 0.14)', 'color': '#10b981'},
}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    monthly_budget = db.Column(db.Float, default=10000.0)
    is_2fa_enabled = db.Column(db.Boolean, default=False)
    otp_code = db.Column(db.String(6), nullable=True)
    otp_expiry = db.Column(db.DateTime, nullable=True)
    expenses = db.relationship('Expense', backref='owner', lazy=True)
    cat_budgets = db.relationship('CategoryBudget', backref='owner', lazy=True)
    goals = db.relationship('SavingsGoal', backref='owner', lazy=True)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    tx_type = db.Column(db.String(20), nullable=False, default='Expense')
    payment_mode = db.Column(db.String(30), nullable=False, default='UPI')
    is_recurring = db.Column(db.Boolean, default=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class CategoryBudget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False)
    monthly_limit = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class SavingsGoal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    target_amount = db.Column(db.Float, nullable=False)
    saved_amount = db.Column(db.Float, default=0.0)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def mask_email(email):
    if '@' not in email:
        return email
    name, domain = email.split('@', 1)
    prefix = name[:2] if len(name) > 2 else name[0]
    return f"{prefix}***@{domain}"
