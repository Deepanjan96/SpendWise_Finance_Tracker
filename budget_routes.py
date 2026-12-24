from flask import render_template, redirect, url_for, request, flash, Response
from flask_login import login_required, current_user
from datetime import date
from collections import defaultdict
import csv
import io
from models import db, Expense, CategoryBudget, SavingsGoal, EXPENSE_CATEGORIES

def register_budget_routes(app):
    @app.route('/budgets')
    @login_required
    def budgets():
        today = date.today()
        cur_month = today.strftime('%Y-%m')
        txs = Expense.query.filter_by(user_id=current_user.id, tx_type='Expense').all()
        monthly_txs = [t for t in txs if t.date.strftime('%Y-%m') == cur_month]

        this_month_spent = sum(t.amount for t in monthly_txs)
        overall_budget = current_user.monthly_budget or 10000.0
        overall_pct = min(round((this_month_spent / overall_budget) * 100, 1), 100) if overall_budget > 0 else 0

        spent_by_cat = defaultdict(float)
        for t in monthly_txs:
            spent_by_cat[t.category] += t.amount

        saved_limits = {cb.category: cb.monthly_limit for cb in CategoryBudget.query.filter_by(user_id=current_user.id).all()}
        cat_budget_cards = []
        for cat in EXPENSE_CATEGORIES:
            lim = saved_limits.get(cat, 0.0)
            spent = spent_by_cat.get(cat, 0.0)
            pct = min(round((spent / lim) * 100, 1), 100) if lim > 0 else 0
            cat_budget_cards.append({'category': cat, 'limit': lim, 'spent': spent, 'pct': pct, 'over': lim > 0 and spent > lim})

        goals = SavingsGoal.query.filter_by(user_id=current_user.id).all()
        return render_template(
            'budgets.html', active_page='budgets', month_name=today.strftime('%B %Y'),
            overall_budget=overall_budget, this_month_spent=this_month_spent,
            overall_pct=overall_pct, cat_budget_cards=cat_budget_cards, goals=goals
        )

    @app.route('/set_budget', methods=['POST'])
    @login_required
    def set_budget():
        try:
            current_user.monthly_budget = max(float(request.form['budget']), 0)
            db.session.commit()
            flash('Monthly budget updated!', 'success')
        except Exception:
            flash('Invalid budget amount.', 'danger')
        return redirect(request.referrer or url_for('budgets'))

    @app.route('/set_category_budget', methods=['POST'])
    @login_required
    def set_category_budget():
        try:
            cat = request.form['category']
            limit = max(float(request.form['limit']), 0)
            cb = CategoryBudget.query.filter_by(user_id=current_user.id, category=cat).first()
            if cb:
                cb.monthly_limit = limit
            else:
                db.session.add(CategoryBudget(category=cat, monthly_limit=limit, user_id=current_user.id))
            db.session.commit()
            flash(f'{cat} limit set to ₹{limit:,.0f}.', 'success')
        except Exception:
            flash('Invalid category limit.', 'danger')
        return redirect(url_for('budgets'))

    @app.route('/add_goal', methods=['POST'])
    @login_required
    def add_goal():
        try:
            name = request.form['name'].strip()
            target = float(request.form['target_amount'])
            saved = float(request.form.get('saved_amount') or 0)
            db.session.add(SavingsGoal(name=name, target_amount=target, saved_amount=saved, user_id=current_user.id))
            db.session.commit()
            flash(f'Goal "{name}" created!', 'success')
        except Exception:
            flash('Enter valid goal details.', 'danger')
        return redirect(url_for('budgets'))

    @app.route('/contribute_goal/<int:id>', methods=['POST'])
    @login_required
    def contribute_goal(id):
        goal = db.get_or_404(SavingsGoal, id)
        if goal.user_id == current_user.id:
            try:
                amt = float(request.form['amount'])
                goal.saved_amount += amt
                db.session.commit()
                flash(f'Added ₹{amt:,.0f} to {goal.name}!', 'success')
            except Exception:
                flash('Invalid amount.', 'danger')
        return redirect(url_for('budgets'))

    @app.route('/delete_goal/<int:id>')
    @login_required
    def delete_goal(id):
        goal = db.get_or_404(SavingsGoal, id)
        if goal.user_id == current_user.id:
            db.session.delete(goal)
            db.session.commit()
            flash('Goal removed.', 'info')
        return redirect(url_for('budgets'))

    @app.route('/analytics')
    @login_required
    def analytics():
        all_tx = Expense.query.filter_by(user_id=current_user.id).all()
        m_inc, m_exp, cat_totals, mode_totals = defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
        for t in all_tx:
            m = t.date.strftime('%Y-%m')
            if t.tx_type == 'Income':
                m_inc[m] += t.amount
            else:
                m_exp[m] += t.amount
                cat_totals[t.category] += t.amount
                mode_totals[t.payment_mode] += t.amount
        months = sorted(set(list(m_inc.keys()) + list(m_exp.keys())))
        return render_template(
            'analytics.html', active_page='analytics', months=months,
            inc_values=[m_inc[m] for m in months], exp_values=[m_exp[m] for m in months],
            cat_labels=list(cat_totals.keys()), cat_values=list(cat_totals.values()),
            mode_labels=list(mode_totals.keys()), mode_values=list(mode_totals.values()),
            tx_count=len(all_tx)
        )

    @app.route('/statement')
    @login_required
    def statement():
        cur_month = date.today().strftime('%Y-%m')
        txs = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
        monthly_txs = [t for t in txs if t.date.strftime('%Y-%m') == cur_month]
        inc = sum(t.amount for t in monthly_txs if t.tx_type == 'Income')
        exp = sum(t.amount for t in monthly_txs if t.tx_type == 'Expense')
        return render_template('statement.html', transactions=monthly_txs, month_label=date.today().strftime('%B %Y'), inc=inc, exp=exp)

    @app.route('/export')
    @login_required
    def export_csv():
        txs = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Type', 'Title', 'Category', 'Payment Mode', 'Amount (INR)'])
        for t in txs:
            writer.writerow([t.date, t.tx_type, t.title, t.category, t.payment_mode, t.amount])
        return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=spendwise_statement.csv'})
