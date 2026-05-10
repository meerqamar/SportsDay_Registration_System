# Sports Day Registration System

**Student:** QAMAR ABBAS
**Roll No:** BCSF23M055
**Semester:** BSCS 6th

## How to Run
1. `pip install -r requirements.txt`
2. `python app.py`
3. Open http://127.0.0.1:5000 in your browser

## Admin Credentials
Email: admin@sportsday.edu
Password: admin123

## Features Implemented
- [x] Student Registration & Login
- [x] Session-based Authentication
- [x] Browse & Register for Sports
- [x] JazzCash Payment Simulation
- [x] Admin CRUD for Sports
- [x] Admin Payment Approval
- [x] Admin Dashboard with Stats
- [x] Template Inheritance (base.html)
- [x] My Registrations & Cancel
- [x] Role-based Access Control (Decorators)
- [x] Password Hashing (werkzeug)
- [x] Flash Messages
- [x] Server-side Form Validation

## Bonus Features
- [x] Search bar on sports list page (by name/venue)
- [x] Pagination on admin registrations page
- [x] Export registrations to CSV from admin panel
- [x] Admin can add/manage multiple JazzCash QR accounts per sport
- [x] Responsive mobile-friendly UI using Bootstrap 5

## Project Structure
```
sports_day/
├── app.py
├── database.py
├── sports_day.db (auto-created)
├── requirements.txt
├── README.md
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   └── images/jazzcash_qr.png
└── templates/
    ├── base.html
    ├── index.html
    ├── auth/
    │   ├── login.html
    │   └── register.html
    ├── student/
    │   ├── dashboard.html
    │   ├── sports_list.html
    │   ├── sport_detail.html
    │   ├── payment.html
    │   └── my_registrations.html
    └── admin/
        ├── dashboard.html
        ├── sports_list.html
        ├── sport_form.html
        └── registrations.html
```
