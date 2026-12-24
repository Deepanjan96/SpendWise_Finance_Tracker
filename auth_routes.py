import json
import os
import secrets
import smtplib
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from email.message import EmailMessage
from flask import render_template, redirect, url_for, request, flash, session
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Expense, mask_email

OTP_EXPIRY_MINUTES = 5

def send_otp_email(user):
    otp = str(secrets.randbelow(900000) + 100000)
    user.otp_code = otp
    user.otp_expiry = datetime.utcnow() + timedelta(minutes=OTP_EXPIRY_MINUTES)
    db.session.commit()

    sender_email = os.getenv("SENDER_EMAIL", "").strip()
    brevo_api_key = os.getenv("BREVO_API_KEY", "").strip()
    sender_pw = os.getenv("SENDER_APP_PASSWORD", "").replace(" ", "").strip()

    html_body = f"""
    <div style="font-family:Inter,Arial,sans-serif;max-width:460px;margin:auto;padding:24px;border:1px solid #e5e7eb;border-radius:14px;">
        <h2 style="color:#6366f1;margin-top:0;">SpendWise Security</h2>
        <p>Hi <strong>{user.username}</strong>, enter this 6-digit code to continue:</p>
        <div style="font-size:32px;font-weight:700;letter-spacing:8px;text-align:center;background:#f3f4f6;padding:16px;border-radius:10px;margin:20px 0;">{otp}</div>
        <p style="font-size:13px;color:#6b7280;">Valid for {OTP_EXPIRY_MINUTES} minutes. Never share this code.</p>
    </div>"""

    # 1. Brevo HTTPS API (Port 443 — works on Render Free Tier)
    if brevo_api_key and sender_email:
        payload = json.dumps({
            "sender": {"name": "SpendWise Security", "email": sender_email},
            "to": [{"email": user.email, "name": user.username}],
            "subject": f"{otp} is your SpendWise verification code",
            "htmlContent": html_body
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.brevo.com/v3/smtp/email",
            data=payload,
            headers={
                "accept": "application/json",
                "api-key": brevo_api_key,
                "content-type": "application/json"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    return True, None
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"\n[BREVO HTTP ERROR {e.code}]: {err_body}\n[FALLBACK OTP for {user.email}]: {otp}\n", flush=True)
            return False, "Brevo rejected the email request. Fallback OTP printed in Render logs."
        except Exception as e:
            print(f"\n[BREVO ERROR]: {e}\n[FALLBACK OTP for {user.email}]: {otp}\n", flush=True)
            return False, "Could not reach Brevo API. Fallback OTP printed in Render logs."

    # 2. Gmail SMTP Fallback (for Local / Kaggle runs)
    if not sender_email or not sender_pw or "YOUR_GMAIL" in sender_email or "YOUR_16_CHAR" in sender_pw:
        print(f"\n[DEV MODE] OTP for {user.email}: {otp}\n", flush=True)
        return False, "Email provider not configured in environment variables. Check logs for test OTP."

    msg = EmailMessage()
    msg['Subject'] = f"{otp} is your SpendWise verification code"
    msg['From'] = f"SpendWise Security <{sender_email}>"
    msg['To'] = user.email
    msg.set_content(f"Hi {user.username},\n\nYour SpendWise 2FA code is: {otp}\nValid for {OTP_EXPIRY_MINUTES} minutes.")
    msg.add_alternative(html_body, subtype='html')

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10) as server:
            server.login(sender_email, sender_pw)
            server.send_message(msg)
        return True, None
    except Exception as e:
        print(f"\n[EMAIL ERROR]: {e}\n[FALLBACK OTP for {user.email}]: {otp}\n", flush=True)
        return False, "Could not send email. Fallback OTP printed in console output."

def register_auth_routes(app):
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        if request.method == 'POST':
            username = request.form['username'].strip()
            email = request.form['email'].strip().lower()
            password = request.form['password']
            if len(password) < 6 or password != request.form['confirm_password']:
                flash('Passwords must match and be at least 6 characters.', 'danger')
                return redirect(url_for('register'))
            if User.query.filter((User.username == username) | (User.email == email)).first():
                flash('Username or email is already registered.', 'danger')
                return redirect(url_for('register'))

            new_user = User(username=username, email=email, password=generate_password_hash(password), is_2fa_enabled=False)
            db.session.add(new_user)
            db.session.commit()

            if 'enable_2fa' in request.form:
                ok, err = send_otp_email(new_user)
                session['pending_2fa_user_id'] = new_user.id
                session['otp_purpose'] = 'enable_2fa'
                session['pending_2fa_remember'] = False
                flash(f'OTP sent to {mask_email(email)}.' if ok else err, 'info' if ok else 'warning')
                return redirect(url_for('verify_2fa'))

            flash('Account created! Please sign in.', 'success')
            return redirect(url_for('login'))
        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        if request.method == 'POST':
            ident = request.form['identifier'].strip()
            pw = request.form['password']
            remember = 'remember' in request.form
            user = User.query.filter((User.username == ident) | (User.email == ident.lower())).first()
            if user and check_password_hash(user.password, pw):
                if user.is_2fa_enabled:
                    ok, err = send_otp_email(user)
                    session['pending_2fa_user_id'] = user.id
                    session['otp_purpose'] = 'login'
                    session['pending_2fa_remember'] = remember
                    flash(f'6-digit OTP sent to {mask_email(user.email)}.' if ok else err, 'info' if ok else 'warning')
                    return redirect(url_for('verify_2fa'))
                login_user(user, remember=remember)
                return redirect(url_for('dashboard'))
            flash('Invalid username/email or password.', 'danger')
        return render_template('login.html')

    @app.route('/verify-2fa', methods=['GET', 'POST'])
    def verify_2fa():
        uid = session.get('pending_2fa_user_id')
        user = db.session.get(User, uid) if uid else None
        if not user:
            return redirect(url_for('login'))
        if request.method == 'POST':
            otp = request.form.get('otp', '').strip()
            if not user.otp_code or not user.otp_expiry or datetime.utcnow() > user.otp_expiry:
                flash('OTP expired. Click Resend OTP.', 'danger')
                return redirect(url_for('verify_2fa'))
            if secrets.compare_digest(otp, user.otp_code):
                purpose = session.pop('otp_purpose', 'login')
                remember = session.pop('pending_2fa_remember', False)
                session.pop('pending_2fa_user_id', None)
                user.otp_code = None
                user.otp_expiry = None
                if purpose == 'enable_2fa':
                    user.is_2fa_enabled = True
                db.session.commit()
                if not current_user.is_authenticated:
                    login_user(user, remember=remember)
                flash('Email OTP verified!', 'success')
                return redirect(url_for('settings' if purpose == 'enable_2fa' else 'dashboard'))
            flash('Incorrect OTP code.', 'danger')
        return render_template('verify_2fa.html', username=user.username, masked_email=mask_email(user.email))

    @app.route('/resend-otp', methods=['POST'])
    def resend_otp():
        uid = session.get('pending_2fa_user_id')
        user = db.session.get(User, uid) if uid else None
        if user:
            ok, err = send_otp_email(user)
            flash(f'New OTP sent to {mask_email(user.email)}.' if ok else err, 'success' if ok else 'warning')
        return redirect(url_for('verify_2fa'))

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        for key in ('pending_2fa_user_id', 'pending_2fa_remember', 'otp_purpose'):
            session.pop(key, None)
        flash('Signed out successfully.', 'info')
        return redirect(url_for('login'))

    @app.route('/settings')
    @login_required
    def settings():
        tx_count = Expense.query.filter_by(user_id=current_user.id).count()
        return render_template('settings.html', active_page='settings', masked_email=mask_email(current_user.email), tx_count=tx_count)

    @app.route('/enable-2fa', methods=['POST'])
    @login_required
    def enable_2fa_request():
        ok, err = send_otp_email(current_user)
        session['pending_2fa_user_id'] = current_user.id
        session['otp_purpose'] = 'enable_2fa'
        session['pending_2fa_remember'] = False
        flash(f'OTP sent to {mask_email(current_user.email)}.' if ok else err, 'info' if ok else 'warning')
        return redirect(url_for('verify_2fa'))

    @app.route('/disable-2fa', methods=['POST'])
    @login_required
    def disable_2fa():
        current_user.is_2fa_enabled = False
        current_user.otp_code = None
        current_user.otp_expiry = None
        db.session.commit()
        flash('Email OTP 2FA disabled.', 'info')
        return redirect(url_for('settings'))

    @app.route('/change-password', methods=['POST'])
    @login_required
    def change_password():
        if not check_password_hash(current_user.password, request.form['current_password']):
            flash('Current password is incorrect.', 'danger')
        elif len(request.form['new_password']) < 6:
            flash('New password must be at least 6 characters.', 'danger')
        else:
            current_user.password = generate_password_hash(request.form['new_password'])
            db.session.commit()
            flash('Password updated!', 'success')
        return redirect(url_for('settings'))
