import os
import calendar
from datetime import datetime, date
from collections import defaultdict
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models import db, login_manager, EXPENSE_CATEGORIES, PAYMENT_MODES, CATEGORY_META, Expense
from auth_routes import register_auth_routes
from budget_routes import register_budget_routes

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-fallback-secret-key')

db_url = os.getenv('DATABASE_URL', 'sqlite:///expenses.db')
if db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager.init_app(app)

@app.context_processor
def inject_globals():
    return {
        'cat_meta': CATEGORY_META,
        'expense_categories': EXPENSE_CATEGORIES,
        'payment_modes': PAYMENT_MODES
    }

register_auth_routes(app)
register_budget_routes(app)

@app.route('/')
def dashboard():
    if not current_user.is_authenticated:
        return render_template('welcome.html')

    all_tx = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc(), Expense.id.desc()).all()
    total_income = sum(t.amount for t in all_tx if t.tx_type == 'Income')
    total_expense = sum(t.amount for t in all_tx if t.tx_type == 'Expense')
    net_balance = total_income - total_expense
    savings_rate = round((net_balance / total_income) * 100, 1) if total_income > 0 else 0

    today = date.today()
    cur_month = today.strftime('%Y-%m')
    this_month_spent = sum(t.amount for t in all_tx if t.tx_type == 'Expense' and t.date.strftime('%Y-%m') == cur_month)

    budget = current_user.monthly_budget or 10000.0
    budget_percent = min(round((this_month_spent / budget) * 100, 1), 100) if budget > 0 else 0

    insights = []
    daily_avg = this_month_spent / max(today.day, 1)
    projected = daily_avg * calendar.monthrange(today.year, today.month)[1]
    if this_month_spent > budget:
        insights.append(f"Over monthly budget by ₹{this_month_spent - budget:,.0f}.")
    elif projected > budget and this_month_spent > 0:
        insights.append(f"At ₹{daily_avg:,.0f}/day, projected spend (~₹{projected:,.0f}) may exceed your ₹{budget:,.0f} budget.")
    elif this_month_spent > 0:
        insights.append(f"On track at ₹{daily_avg:,.0f}/day — within your ₹{budget:,.0f} budget.")

    cat_totals = defaultdict(float)
    for t in all_tx:
        if t.tx_type == 'Expense':
            cat_totals[t.category] += t.amount
    top_category = max(cat_totals, key=cat_totals.get) if cat_totals else "None"
    if top_category != "None" and total_expense > 0:
        insights.append(f"{top_category} accounts for {round((cat_totals[top_category]/total_expense)*100)}% of spending.")

    seen_rec, recurring_bills = set(), []
    for t in all_tx:
        if t.is_recurring and t.title.lower() not in seen_rec:
            seen_rec.add(t.title.lower())
            recurring_bills.append(t)

    return render_template(
        'dashboard.html', active_page='dashboard', today_label=today.strftime('%A, %d %B %Y'),
        recent_tx=all_tx[:5], total_income=total_income, total_expense=total_expense,
        net_balance=net_balance, savings_rate=savings_rate, this_month_spent=this_month_spent,
        top_category=top_category, budget=budget, budget_percent=budget_percent,
        insights=insights, recurring_bills=recurring_bills,
        cat_labels=list(cat_totals.keys()), cat_values=list(cat_totals.values())
    )

@app.route('/add', methods=['POST'])
@login_required
def add_entry():
    next_url = request.form.get('next') or url_for('dashboard')
    try:
        title = request.form['title'].strip()
        amount = float(request.form['amount'])
        tx_type = request.form.get('tx_type', 'Expense')
        category = 'Income' if tx_type == 'Income' else request.form['category']
        db.session.add(Expense(
            title=title, amount=amount, category=category, tx_type=tx_type,
            payment_mode=request.form.get('payment_mode', 'UPI'),
            is_recurring='is_recurring' in request.form,
            date=datetime.strptime(request.form['date'], '%Y-%m-%d').date(),
            user_id=current_user.id
        ))
        db.session.commit()
        flash(f'{tx_type} "{title}" (₹{amount:,.0f}) saved!', 'success')
    except Exception:
        flash('Please enter valid details.', 'danger')
    return redirect(next_url)

@app.route('/transactions')
@login_required
def transactions():
    f_type = request.args.get('type', 'All')
    f_cat = request.args.get('category', 'All')
    f_mode = request.args.get('mode', 'All')
    f_sort = request.args.get('sort', 'newest')
    f_start = request.args.get('start_date', '')
    f_end = request.args.get('end_date', '')

    q = Expense.query.filter_by(user_id=current_user.id)
    if f_type != 'All': q = q.filter_by(tx_type=f_type)
    if f_cat != 'All': q = q.filter_by(category=f_cat)
    if f_mode != 'All': q = q.filter_by(payment_mode=f_mode)

    try:
        if f_start:
            q = q.filter(Expense.date >= datetime.strptime(f_start, '%Y-%m-%d').date())
        if f_end:
            q = q.filter(Expense.date <= datetime.strptime(f_end, '%Y-%m-%d').date())
    except ValueError:
        flash('Invalid date filter ignored.', 'warning')

    tx_list = q.all()
    if f_sort == 'oldest': tx_list.sort(key=lambda t: (t.date, t.id))
    elif f_sort == 'high': tx_list.sort(key=lambda t: t.amount, reverse=True)
    elif f_sort == 'low': tx_list.sort(key=lambda t: t.amount)
    else: tx_list.sort(key=lambda t: (t.date, t.id), reverse=True)

    return render_template(
        'transactions.html', active_page='transactions', transactions=tx_list,
        filtered_inc=sum(t.amount for t in tx_list if t.tx_type == 'Income'),
        filtered_exp=sum(t.amount for t in tx_list if t.tx_type == 'Expense'),
        f_type=f_type, f_cat=f_cat, f_mode=f_mode, f_sort=f_sort,
        f_start=f_start, f_end=f_end
    )

@app.route('/log_recurring/<int:id>')
@login_required
def log_recurring(id):
    orig = db.get_or_404(Expense, id)
    if orig.user_id == current_user.id:
        db.session.add(Expense(
            title=orig.title, amount=orig.amount, category=orig.category,
            tx_type=orig.tx_type, payment_mode=orig.payment_mode,
            is_recurring=True, date=date.today(), user_id=current_user.id
        ))
        db.session.commit()
        flash(f'Logged {orig.title} (₹{orig.amount:,.0f}) for today.', 'success')
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_expense(id):
    exp = db.get_or_404(Expense, id)
    if exp.user_id != current_user.id:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        exp.title = request.form['title'].strip()
        exp.amount = float(request.form['amount'])
        exp.tx_type = request.form.get('tx_type', 'Expense')
        exp.category = 'Income' if exp.tx_type == 'Income' else request.form['category']
        exp.payment_mode = request.form.get('payment_mode', 'UPI')
        exp.is_recurring = 'is_recurring' in request.form
        exp.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        db.session.commit()
        flash('Transaction updated!', 'success')
        return redirect(url_for('transactions'))
    return render_template('edit.html', active_page='transactions', expense=exp)

@app.route('/delete/<int:id>')
@login_required
def delete_expense(id):
    exp = db.get_or_404(Expense, id)
    if exp.user_id == current_user.id:
        db.session.delete(exp)
        db.session.commit()
        flash('Transaction deleted.', 'info')
    return redirect(request.referrer or url_for('transactions'))

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)))
