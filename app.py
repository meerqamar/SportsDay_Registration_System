# app.py
# Main Flask application — Sports Day Registration System
# Routes: Authentication, Student, Admin modules

import csv
import io
import re
from datetime import datetime
from functools import wraps

from flask import (Flask, Response, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from database import close_db, get_db, init_db

app = Flask(__name__)
app.secret_key = 'sportsday-flask-2026-secret-key-x9f2'


# ====================================================================
#  DECORATORS — DRY session checks for protected routes
# ====================================================================

def login_required(f):
    """Redirect to /login if user is not authenticated."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Redirect to /login if user is not an authenticated admin."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if session.get('user_role') != 'admin':
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ====================================================================
#  TEARDOWN — close DB connection after every request
# ====================================================================

@app.teardown_appcontext
def teardown_db(exception):
    """Ensure the database connection is closed after each request."""
    pass  # We open/close connections within each route explicitly.


# ====================================================================
#  CONTEXT PROCESSOR — make session data available in all templates
# ====================================================================

@app.context_processor
def inject_session():
    """Inject session variables into all Jinja2 templates."""
    return dict(session=session)


# ====================================================================
#  HOME PAGE — Public
# ====================================================================

@app.route('/')
def index():
    """Public landing page showing active sports."""
    db = get_db()
    sports = db.execute('SELECT * FROM sports WHERE is_active = 1').fetchall()
    close_db(db)
    return render_template('index.html', sports=sports)


# ====================================================================
#  AUTHENTICATION MODULE
# ====================================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Student registration with full server-side validation."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        # --- Server-side validation ---
        errors = []
        if not name:
            errors.append('Full Name is required.')
        if not email:
            errors.append('Email is required.')
        elif not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            errors.append('Please enter a valid email address.')
        if not phone:
            errors.append('Phone number is required.')
        elif not re.match(r'^0\d{2,4}-?\d{7,8}$', phone):
            errors.append('Phone format should be like 03XX-XXXXXXX.')
        if not password:
            errors.append('Password is required.')
        elif len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register.html',
                                   name=name, email=email, phone=phone)

        # Check for duplicate email
        db = get_db()
        existing = db.execute('SELECT id FROM users WHERE email = ?',
                              (email,)).fetchone()
        if existing:
            flash('An account with this email already exists.', 'danger')
            close_db(db)
            return render_template('auth/register.html',
                                   name=name, email=email, phone=phone)

        # Insert new user
        hashed = generate_password_hash(password)
        now = datetime.now().isoformat()
        db.execute(
            'INSERT INTO users (name, email, phone, password, role, created_at) '
            'VALUES (?, ?, ?, ?, ?, ?)',
            (name, email, phone, hashed, 'student', now)
        )
        db.commit()
        close_db(db)
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('auth/register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login route — sets session variables on success."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email = ?',
                          (email,)).fetchone()
        close_db(db)

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))

        flash('Invalid credentials.', 'danger')

    return render_template('auth/login.html')


@app.route('/logout')
def logout():
    """Clear the session and redirect to home."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ====================================================================
#  STUDENT MODULE
# ====================================================================

@app.route('/dashboard')
@login_required
def student_dashboard():
    """Student dashboard with registration summary."""
    db = get_db()
    user_id = session['user_id']

    # Summary counts
    total = db.execute(
        'SELECT COUNT(*) FROM registrations WHERE user_id = ?',
        (user_id,)).fetchone()[0]
    pending = db.execute(
        'SELECT COUNT(*) FROM registrations WHERE user_id = ? AND payment_status = ?',
        (user_id, 'pending')).fetchone()[0]
    approved = db.execute(
        'SELECT COUNT(*) FROM registrations WHERE user_id = ? AND payment_status = ?',
        (user_id, 'approved')).fetchone()[0]

    # Recent registrations with sport details
    registrations = db.execute('''
        SELECT r.*, s.name as sport_name, s.fee, s.venue, s.event_date
        FROM registrations r
        JOIN sports s ON r.sport_id = s.id
        WHERE r.user_id = ?
        ORDER BY r.registered_at DESC
    ''', (user_id,)).fetchall()

    close_db(db)
    return render_template('student/dashboard.html',
                           total=total, pending=pending, approved=approved,
                           registrations=registrations)


@app.route('/sports')
@login_required
def browse_sports():
    """Browse all active sports with search support."""
    search = request.args.get('search', '').strip()
    db = get_db()

    if search:
        sports = db.execute(
            "SELECT * FROM sports WHERE is_active = 1 AND "
            "(name LIKE ? OR venue LIKE ?)",
            (f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        sports = db.execute(
            'SELECT * FROM sports WHERE is_active = 1'
        ).fetchall()

    # Get registration status and slot counts for the logged-in student
    user_id = session['user_id']
    registered_ids = set()
    rows = db.execute(
        'SELECT sport_id FROM registrations WHERE user_id = ?',
        (user_id,)
    ).fetchall()
    for row in rows:
        registered_ids.add(row['sport_id'])

    # Count current registrations per sport
    slot_counts = {}
    for sport in sports:
        cnt = db.execute(
            'SELECT COUNT(*) FROM registrations WHERE sport_id = ?',
            (sport['id'],)
        ).fetchone()[0]
        slot_counts[sport['id']] = cnt

    close_db(db)
    return render_template('student/sports_list.html',
                           sports=sports, registered_ids=registered_ids,
                           slot_counts=slot_counts, search=search)


@app.route('/sports/<int:sport_id>', methods=['GET', 'POST'])
@login_required
def sport_detail(sport_id):
    """View sport details and register."""
    db = get_db()
    sport = db.execute('SELECT * FROM sports WHERE id = ?',
                       (sport_id,)).fetchone()
    if not sport:
        flash('Sport not found.', 'danger')
        close_db(db)
        return redirect(url_for('browse_sports'))

    user_id = session['user_id']

    # Check if already registered
    existing = db.execute(
        'SELECT id FROM registrations WHERE user_id = ? AND sport_id = ?',
        (user_id, sport_id)
    ).fetchone()

    # Count current registrations for slot availability
    current_count = db.execute(
        'SELECT COUNT(*) FROM registrations WHERE sport_id = ?',
        (sport_id,)
    ).fetchone()[0]

    if request.method == 'POST':
        if existing:
            flash('You are already registered for this sport.', 'warning')
            close_db(db)
            return redirect(url_for('sport_detail', sport_id=sport_id))

        if current_count >= sport['max_players']:
            flash('Sorry, all slots are filled for this sport.', 'danger')
            close_db(db)
            return redirect(url_for('sport_detail', sport_id=sport_id))

        if not sport['is_active']:
            flash('This sport is currently closed for registration.', 'danger')
            close_db(db)
            return redirect(url_for('sport_detail', sport_id=sport_id))

        now = datetime.now().isoformat()
        cursor = db.execute(
            'INSERT INTO registrations (user_id, sport_id, payment_status, registered_at) '
            'VALUES (?, ?, ?, ?)',
            (user_id, sport_id, 'pending', now)
        )
        db.commit()
        reg_id = cursor.lastrowid
        close_db(db)
        flash('Registration successful! Please complete your payment.', 'success')
        return redirect(url_for('payment', registration_id=reg_id))

    close_db(db)
    return render_template('student/sport_detail.html',
                           sport=sport, already_registered=bool(existing),
                           slots_remaining=sport['max_players'] - current_count)


@app.route('/pay/<int:registration_id>', methods=['GET', 'POST'])
@login_required
def payment(registration_id):
    """Payment page — show QR code and accept transaction ID."""
    db = get_db()
    reg = db.execute('''
        SELECT r.*, s.name as sport_name, s.fee, s.jazzcash_accounts
        FROM registrations r
        JOIN sports s ON r.sport_id = s.id
        WHERE r.id = ?
    ''', (registration_id,)).fetchone()

    if not reg:
        flash('Registration not found.', 'danger')
        close_db(db)
        return redirect(url_for('student_dashboard'))

    # Ownership check
    if reg['user_id'] != session['user_id']:
        flash('Unauthorized access.', 'danger')
        close_db(db)
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        txn_id = request.form.get('transaction_id', '').strip()
        if not txn_id:
            flash('Please enter your JazzCash Transaction ID.', 'danger')
            close_db(db)
            return render_template('student/payment.html', reg=reg)

        db.execute(
            'UPDATE registrations SET payment_ref = ? WHERE id = ?',
            (txn_id, registration_id)
        )
        db.commit()
        close_db(db)
        flash('Payment reference submitted. Awaiting admin approval.', 'success')
        return redirect(url_for('student_dashboard'))

    close_db(db)
    return render_template('student/payment.html', reg=reg)


@app.route('/my-registrations')
@login_required
def my_registrations():
    """List all registrations for the logged-in student."""
    db = get_db()
    registrations = db.execute('''
        SELECT r.*, s.name as sport_name, s.fee, s.venue, s.event_date
        FROM registrations r
        JOIN sports s ON r.sport_id = s.id
        WHERE r.user_id = ?
        ORDER BY r.registered_at DESC
    ''', (session['user_id'],)).fetchall()
    close_db(db)
    return render_template('student/my_registrations.html',
                           registrations=registrations)


@app.route('/cancel/<int:registration_id>', methods=['POST'])
@login_required
def cancel_registration(registration_id):
    """Cancel a pending registration — ownership verified."""
    db = get_db()
    reg = db.execute('SELECT * FROM registrations WHERE id = ?',
                     (registration_id,)).fetchone()

    if not reg:
        flash('Registration not found.', 'danger')
        close_db(db)
        return redirect(url_for('my_registrations'))

    # Ownership check
    if reg['user_id'] != session['user_id']:
        flash('Unauthorized access.', 'danger')
        close_db(db)
        return redirect(url_for('my_registrations'))

    if reg['payment_status'] != 'pending':
        flash('Only pending registrations can be cancelled.', 'warning')
        close_db(db)
        return redirect(url_for('my_registrations'))

    db.execute('DELETE FROM registrations WHERE id = ?', (registration_id,))
    db.commit()
    close_db(db)
    flash('Registration cancelled successfully.', 'success')
    return redirect(url_for('my_registrations'))


# ====================================================================
#  ADMIN MODULE
# ====================================================================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard with aggregate statistics."""
    db = get_db()

    total_students = db.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'student'"
    ).fetchone()[0]
    total_sports = db.execute(
        'SELECT COUNT(*) FROM sports'
    ).fetchone()[0]
    total_registrations = db.execute(
        'SELECT COUNT(*) FROM registrations'
    ).fetchone()[0]
    pending_payments = db.execute(
        "SELECT COUNT(*) FROM registrations WHERE payment_status = 'pending'"
    ).fetchone()[0]
    revenue = db.execute('''
        SELECT COALESCE(SUM(s.fee), 0)
        FROM registrations r
        JOIN sports s ON r.sport_id = s.id
        WHERE r.payment_status = 'approved'
    ''').fetchone()[0]

    # Recent 10 registrations
    recent = db.execute('''
        SELECT r.*, u.name as student_name, s.name as sport_name
        FROM registrations r
        JOIN users u ON r.user_id = u.id
        JOIN sports s ON r.sport_id = s.id
        ORDER BY r.registered_at DESC
        LIMIT 10
    ''').fetchall()

    close_db(db)
    return render_template('admin/dashboard.html',
                           total_students=total_students,
                           total_sports=total_sports,
                           total_registrations=total_registrations,
                           pending_payments=pending_payments,
                           revenue=revenue,
                           recent=recent)


@app.route('/admin/sports')
@admin_required
def admin_sports():
    """List all sports for admin management."""
    db = get_db()
    sports = db.execute('SELECT * FROM sports ORDER BY created_at DESC').fetchall()

    # Count registrations per sport for delete protection
    reg_counts = {}
    for sport in sports:
        cnt = db.execute(
            'SELECT COUNT(*) FROM registrations WHERE sport_id = ?',
            (sport['id'],)
        ).fetchone()[0]
        reg_counts[sport['id']] = cnt

    close_db(db)
    return render_template('admin/sports_list.html',
                           sports=sports, reg_counts=reg_counts)


@app.route('/admin/sports/add', methods=['GET', 'POST'])
@admin_required
def admin_add_sport():
    """Add a new sport."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        rules = request.form.get('rules', '').strip()
        fee = request.form.get('fee', '0').strip()
        max_players = request.form.get('max_players', '20').strip()
        venue = request.form.get('venue', '').strip()
        event_date = request.form.get('event_date', '').strip()
        jazzcash_accounts = request.form.get('jazzcash_accounts', '').strip()

        # Validation
        errors = []
        if not name:
            errors.append('Sport name is required.')
        try:
            fee = float(fee)
            if fee < 0:
                errors.append('Fee must be a non-negative number.')
        except ValueError:
            errors.append('Fee must be a valid number.')
            fee = 0
        try:
            max_players = int(max_players)
            if max_players < 1:
                errors.append('Max players must be a positive integer.')
        except ValueError:
            errors.append('Max players must be a valid integer.')
            max_players = 20

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/sport_form.html', action='Add',
                                   sport={'name': name, 'description': description,
                                          'rules': rules, 'fee': fee,
                                          'max_players': max_players, 'venue': venue,
                                          'event_date': event_date})

        db = get_db()
        # Check unique name
        exists = db.execute('SELECT id FROM sports WHERE name = ?',
                            (name,)).fetchone()
        if exists:
            flash('A sport with this name already exists.', 'danger')
            close_db(db)
            return render_template('admin/sport_form.html', action='Add',
                                   sport={'name': name, 'description': description,
                                          'rules': rules, 'fee': fee,
                                          'max_players': max_players, 'venue': venue,
                                          'event_date': event_date})

        now = datetime.now().isoformat()
        db.execute(
            'INSERT INTO sports (name, description, rules, fee, max_players, '
            'venue, event_date, jazzcash_accounts, is_active, created_at) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)',
            (name, description, rules, fee, max_players, venue, event_date, jazzcash_accounts, now)
        )
        db.commit()
        close_db(db)
        flash(f'Sport "{name}" added successfully.', 'success')
        return redirect(url_for('admin_sports'))

    return render_template('admin/sport_form.html', action='Add', sport=None)


@app.route('/admin/sports/edit/<int:sport_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_sport(sport_id):
    """Edit an existing sport."""
    db = get_db()
    sport = db.execute('SELECT * FROM sports WHERE id = ?',
                       (sport_id,)).fetchone()
    if not sport:
        flash('Sport not found.', 'danger')
        close_db(db)
        return redirect(url_for('admin_sports'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        rules = request.form.get('rules', '').strip()
        fee = request.form.get('fee', '0').strip()
        max_players = request.form.get('max_players', '20').strip()
        venue = request.form.get('venue', '').strip()
        event_date = request.form.get('event_date', '').strip()
        jazzcash_accounts = request.form.get('jazzcash_accounts', '').strip()

        errors = []
        if not name:
            errors.append('Sport name is required.')
        try:
            fee = float(fee)
            if fee < 0:
                errors.append('Fee must be a non-negative number.')
        except ValueError:
            errors.append('Fee must be a valid number.')
            fee = 0
        try:
            max_players = int(max_players)
            if max_players < 1:
                errors.append('Max players must be a positive integer.')
        except ValueError:
            errors.append('Max players must be a valid integer.')
            max_players = 20

        if errors:
            for e in errors:
                flash(e, 'danger')
            close_db(db)
            return render_template('admin/sport_form.html', action='Edit',
                                   sport={'id': sport_id, 'name': name,
                                          'description': description,
                                          'rules': rules, 'fee': fee,
                                          'max_players': max_players, 'venue': venue,
                                          'event_date': event_date})

        # Check name uniqueness (excluding current sport)
        exists = db.execute(
            'SELECT id FROM sports WHERE name = ? AND id != ?',
            (name, sport_id)
        ).fetchone()
        if exists:
            flash('A sport with this name already exists.', 'danger')
            close_db(db)
            return render_template('admin/sport_form.html', action='Edit',
                                   sport={'id': sport_id, 'name': name,
                                          'description': description,
                                          'rules': rules, 'fee': fee,
                                          'max_players': max_players, 'venue': venue,
                                          'event_date': event_date})

        db.execute(
            'UPDATE sports SET name=?, description=?, rules=?, fee=?, '
            'max_players=?, venue=?, event_date=?, jazzcash_accounts=? WHERE id=?',
            (name, description, rules, fee, max_players, venue, event_date, jazzcash_accounts,
             sport_id)
        )
        db.commit()
        close_db(db)
        flash(f'Sport "{name}" updated successfully.', 'success')
        return redirect(url_for('admin_sports'))

    close_db(db)
    return render_template('admin/sport_form.html', action='Edit', sport=sport)


@app.route('/admin/sports/delete/<int:sport_id>', methods=['POST'])
@admin_required
def admin_delete_sport(sport_id):
    """Delete a sport only if no registrations exist."""
    db = get_db()
    reg_count = db.execute(
        'SELECT COUNT(*) FROM registrations WHERE sport_id = ?',
        (sport_id,)
    ).fetchone()[0]

    if reg_count > 0:
        flash('Cannot delete sport with active registrations.', 'danger')
        close_db(db)
        return redirect(url_for('admin_sports'))

    db.execute('DELETE FROM sports WHERE id = ?', (sport_id,))
    db.commit()
    close_db(db)
    flash('Sport deleted successfully.', 'success')
    return redirect(url_for('admin_sports'))


@app.route('/admin/sports/toggle/<int:sport_id>', methods=['POST'])
@admin_required
def admin_toggle_sport(sport_id):
    """Toggle a sport's active/inactive status."""
    db = get_db()
    sport = db.execute('SELECT is_active FROM sports WHERE id = ?',
                       (sport_id,)).fetchone()
    if not sport:
        flash('Sport not found.', 'danger')
        close_db(db)
        return redirect(url_for('admin_sports'))

    new_status = 0 if sport['is_active'] else 1
    db.execute('UPDATE sports SET is_active = ? WHERE id = ?',
               (new_status, sport_id))
    db.commit()
    close_db(db)

    status_text = 'activated' if new_status else 'deactivated'
    flash(f'Sport {status_text} successfully.', 'success')
    return redirect(url_for('admin_sports'))


@app.route('/admin/registrations')
@admin_required
def admin_registrations():
    """View all registrations with filter support and pagination."""
    status_filter = request.args.get('status', '').strip()
    sport_filter = request.args.get('sport', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 10

    db = get_db()

    # Build query with optional filters
    query = '''
        SELECT r.*, u.name as student_name, u.email as student_email,
               s.name as sport_name, s.fee
        FROM registrations r
        JOIN users u ON r.user_id = u.id
        JOIN sports s ON r.sport_id = s.id
        WHERE 1=1
    '''
    count_query = '''
        SELECT COUNT(*)
        FROM registrations r
        JOIN users u ON r.user_id = u.id
        JOIN sports s ON r.sport_id = s.id
        WHERE 1=1
    '''
    params = []

    if status_filter:
        query += ' AND r.payment_status = ?'
        count_query += ' AND r.payment_status = ?'
        params.append(status_filter)
    if sport_filter:
        query += ' AND s.name = ?'
        count_query += ' AND s.name = ?'
        params.append(sport_filter)

    # Get total count for pagination
    total = db.execute(count_query, params).fetchone()[0]
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)

    query += ' ORDER BY r.registered_at DESC LIMIT ? OFFSET ?'
    params.extend([per_page, (page - 1) * per_page])

    registrations = db.execute(query, params).fetchall()

    # Get list of sports for the filter dropdown
    sports = db.execute('SELECT DISTINCT name FROM sports ORDER BY name').fetchall()

    close_db(db)
    return render_template('admin/registrations.html',
                           registrations=registrations,
                           status_filter=status_filter,
                           sport_filter=sport_filter,
                           sports=sports,
                           page=page, total_pages=total_pages)


@app.route('/admin/payment/<int:registration_id>', methods=['POST'])
@admin_required
def admin_update_payment(registration_id):
    """Approve or reject a registration's payment status."""
    new_status = request.form.get('status', '').strip()
    if new_status not in ('approved', 'rejected'):
        flash('Invalid status value.', 'danger')
        return redirect(url_for('admin_registrations'))

    db = get_db()
    db.execute(
        'UPDATE registrations SET payment_status = ? WHERE id = ?',
        (new_status, registration_id)
    )
    db.commit()
    close_db(db)
    flash(f'Payment status updated to "{new_status}".', 'success')
    return redirect(url_for('admin_registrations'))


# ====================================================================
#  BONUS — Export registrations to CSV
# ====================================================================

@app.route('/admin/registrations/export')
@admin_required
def export_registrations():
    """Export all registrations as a downloadable CSV file."""
    db = get_db()
    registrations = db.execute('''
        SELECT u.name as student_name, u.email, s.name as sport_name,
               s.fee, s.venue, r.payment_ref, r.payment_status, r.registered_at
        FROM registrations r
        JOIN users u ON r.user_id = u.id
        JOIN sports s ON r.sport_id = s.id
        ORDER BY r.registered_at DESC
    ''').fetchall()
    close_db(db)

    output = io.StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(['Student Name', 'Email', 'Sport', 'Fee (PKR)',
                     'Venue', 'Transaction ID', 'Payment Status', 'Date'])
    for r in registrations:
        writer.writerow([r['student_name'], r['email'], r['sport_name'],
                         r['fee'], r['venue'], r['payment_ref'] or '',
                         r['payment_status'], r['registered_at']])

    csv_content = '\ufeff' + output.getvalue()
    output.close()
    return Response(
        csv_content,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=registrations.csv'}
    )


# ====================================================================
#  ENTRY POINT
# ====================================================================

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
