import os
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['SECRET_KEY'] = 'pytest-secret-key'

import pytest
from app import app, db
from models import Expense

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.app_context():
        db.drop_all()
        db.create_all()
        with app.test_client() as c:
            yield c

def signup_and_login(client):
    client.post('/register', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    return client.post('/login', data={
        'identifier': 'testuser',
        'password': 'password123'
    }, follow_redirects=True)

def test_protected_route_redirects_guest(client):
    res = client.get('/transactions')
    assert res.status_code == 302
    assert '/login' in res.headers['Location']

def test_signup_login_and_logout(client):
    res = signup_and_login(client)
    assert res.status_code == 200
    assert b'testuser' in res.data
    out = client.get('/logout', follow_redirects=True)
    assert b'Signed out successfully' in out.data

def test_expense_crud_and_date_filter(client):
    signup_and_login(client)

    # Create two expenses on different dates
    client.post('/add', data={
        'title': 'Swiggy Dinner', 'amount': '350', 'tx_type': 'Expense',
        'category': 'Food', 'payment_mode': 'UPI', 'date': '2026-11-10'
    }, follow_redirects=True)
    client.post('/add', data={
        'title': 'Metro Card', 'amount': '200', 'tx_type': 'Expense',
        'category': 'Travel', 'payment_mode': 'Card', 'date': '2026-12-15'
    }, follow_redirects=True)

    # Filter by date range (December only)
    res = client.get('/transactions?start_date=2026-12-01&end_date=2026-12-31')
    assert b'Metro Card' in res.data
    assert b'Swiggy Dinner' not in res.data

    # Update expense
    with app.app_context():
        exp = Expense.query.filter_by(title='Metro Card').first()
        exp_id = exp.id
    client.post(f'/edit/{exp_id}', data={
        'title': 'Metro Pass Updated', 'amount': '500', 'tx_type': 'Expense',
        'category': 'Travel', 'payment_mode': 'UPI', 'date': '2026-12-15'
    }, follow_redirects=True)
    assert b'Metro Pass Updated' in client.get('/transactions').data

    # Delete expense
    client.get(f'/delete/{exp_id}', follow_redirects=True)
    assert b'Metro Pass Updated' not in client.get('/transactions').data

def test_analytics_and_csv_export(client):
    signup_and_login(client)
    assert client.get('/analytics').status_code == 200
    csv_res = client.get('/export')
    assert csv_res.status_code == 200
    assert 'text/csv' in csv_res.content_type
