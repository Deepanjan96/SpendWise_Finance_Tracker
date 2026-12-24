# SpendWise — Personal Expense & Finance Tracker

A full-stack personal finance web application built with **Python (Flask)**, **SQLite (SQLAlchemy)**, **Bootstrap 5**, and **Chart.js**. SpendWise helps users track daily income and expenses, enforce monthly category budgets, monitor savings goals, and protect their financial data with **Email OTP 2-Factor Authentication (2FA)**.

**Live Demo:** [https://spendwise-finance-tracker-g6za.onrender.com/](https://spendwise-finance-tracker-g6za.onrender.com/)  
*(Note: Hosted on Render's free tier — initial load may take 30–50 seconds while the server wakes up.)*

---

## Key Features

* **Secure Authentication & Email OTP 2FA:** Password hashing via Werkzeug, session management with Flask-Login, password strength meter, and 6-digit expiring Email OTP verification via Gmail SMTP.
* **Multi-Screen Fintech UI:** Responsive Dark Slate / Light Mode interface with a desktop sidebar, mobile bottom navigation bar, floating toast notifications, and a slide-in transaction drawer.
* **Voice-to-Expense & Auto-Categorisation:** Uses the Web Speech API (`en-IN`) to extract amounts and titles by voice, automatically fills today's local date, and tags categories in real time while typing.
* **Full Transaction Ledger & Filters:** Create, edit, and delete Income/Expense entries with live search, payment mode tracking (UPI, Cash, Card, Net Banking), date range filters, category filters, and sorting.
* **Budgets, Recurring Bills & Savings Goals:** Overall and category-wise monthly spending limits with progress alerts, one-tap recurring bill logging, and custom savings targets.
* **Analytics & Exports:** Interactive Chart.js dashboards (Monthly Spending Trend line chart, Income vs. Expense bar chart, Category doughnut chart, and Payment Mode split), one-click CSV download, and printable monthly PDF statements.

---

## Screenshots

### Welcome & Authentication
| Welcome Screen | Sign Up (with 2FA Toggle) |
| :---: | :---: |
| ![Welcome Screen](screenshots/Home.jpg) | ![Sign Up](screenshots/Register.jpg) |

| Sign In | Profile & Email OTP 2FA Security |
| :---: | :---: |
| ![Login](screenshots/Login.jpg) | ![Profile and Security](screenshots/Profile%20%26%20Security.jpg) |

### Dashboard, Quick Entry & Budgets
| Overview Dashboard | Slide-In Add Entry Drawer |
| :---: | :---: |
| ![Home Dashboard](screenshots/Home%20Dashboard.jpg) | ![Add Expense](screenshots/Add%20Expense.jpg) |

| Expense / Income Mode Toggle | Budgets & Savings Goals |
| :---: | :---: |
| ![Add Income or Expense](screenshots/AddIncOrExp.jpg) | ![Budgets and Goals](screenshots/Budgets.jpg) |

### Analytics & Statements
| Analytics & Spending Charts | Reports View |
| :---: | :---: |
| ![Reports and Analytics](screenshots/Reports%20%26%20Analytics.jpg) | ![Reports](screenshots/Reports.jpg) |

| Printable Monthly PDF Statement |
| :---: |
| ![Monthly PDF Statement](screenshots/TRX%20report%20PDF.jpg) |

---

## Tech Stack

* **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Gunicorn, python-dotenv
* **Database:** SQLite (PostgreSQL-ready via `DATABASE_URL`)
* **Frontend:** HTML5 (Jinja2), CSS3, Bootstrap 5, Bootstrap Icons, Chart.js, Web Speech API
* **Testing & Deployment:** pytest, Render

---

## Project Structure

```text
SpendWise_Finance_Tracker/
├── app.py                # Main Flask app, dashboard, ledger & CRUD routes
├── models.py             # SQLAlchemy models (User, Expense, CategoryBudget, SavingsGoal)
├── auth_routes.py        # Signup, Login, Email OTP 2FA, Logout & Settings routes
├── budget_routes.py      # Budgets, Savings Goals, Analytics, CSV & PDF routes
├── test_app.py           # Automated pytest unit tests
├── requirements.txt      # Production Python dependencies
├── Procfile              # Gunicorn start command for Render
├── static/               # Custom fintech CSS (style.css) & client JS (app.js)
├── templates/            # Jinja2 HTML screens
└── screenshots/          # Application UI screenshots
