"""
Kumari Residency - Premium Resort Booking Platform
Flask Backend Application
"""

import os
import sqlite3
import secrets
import smtplib
from datetime import datetime, date, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify, g
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'kumari-residency-secret-key-2024')

DATABASE = os.path.join(os.path.dirname(__file__), 'database.db')
SCHEMA = os.path.join(os.path.dirname(__file__), 'database', 'schema.sql')

# Email configuration
MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
MAIL_ENABLED = bool(MAIL_USERNAME and MAIL_PASSWORD)

GST_RATE = 0.18
SERVICE_CHARGES = {
    'airport_pickup': 1500,
    'breakfast': 800,
    'pool_access': 500,
    'spa_service': 2500,
    'extra_bed': 1200,
}


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    with open(SCHEMA, 'r', encoding='utf-8') as f:
        db.executescript(f.read())
    # Set proper admin password hash
    admin_hash = generate_password_hash('admin123')
    db.execute('UPDATE admins SET password_hash = ? WHERE username = ?', (admin_hash, 'admin'))
    db.commit()
    db.close()


def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id


# ---------------------------------------------------------------------------
# Email notifications
# ---------------------------------------------------------------------------

def send_email(to_email, subject, body):
    if not MAIL_ENABLED:
        app.logger.info('Email disabled. Would send to %s: %s', to_email, subject)
        return False
    try:
        msg = MIMEMultipart()
        msg['From'] = MAIL_USERNAME
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))
        with smtplib.SMTP(MAIL_SERVER, MAIL_PORT) as server:
            server.starttls()
            server.login(MAIL_USERNAME, MAIL_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        app.logger.error('Email error: %s', e)
        return False


def email_template(title, content):
    return f"""
    <html><body style="font-family:Georgia,serif;background:#0a1628;color:#fff;padding:40px;">
    <div style="max-width:600px;margin:0 auto;background:#1a2744;padding:30px;border:2px solid #c9a227;">
    <h1 style="color:#c9a227;text-align:center;">Kumari Residency</h1>
    <h2 style="color:#fff;">{title}</h2>
    {content}
    <p style="color:#888;margin-top:30px;text-align:center;">Premium Resort & Residency</p>
    </div></body></html>
    """


# ---------------------------------------------------------------------------
# Auth decorators
# ---------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'customer_id' not in session and 'admin_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Admin access required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def calculate_booking_amount(room_price, check_in, check_out, num_rooms, services):
    try:
        d1 = datetime.strptime(check_in, '%Y-%m-%d').date()
        d2 = datetime.strptime(check_out, '%Y-%m-%d').date()
        nights = max((d2 - d1).days, 1)
    except ValueError:
        nights = 1
    base = room_price * nights * num_rooms
    extras = sum(SERVICE_CHARGES.get(k, 0) for k, v in services.items() if v)
    subtotal = base + extras
    gst = round(subtotal * GST_RATE, 2)
    total = round(subtotal + gst, 2)
    return nights, subtotal, gst, total


def generate_transaction_id():
    return f'KR{datetime.now().strftime("%Y%m%d%H%M%S")}{secrets.token_hex(3).upper()}'


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    testimonials = query_db('SELECT * FROM testimonials ORDER BY created_at DESC LIMIT 4')
    return render_template('index.html', testimonials=testimonials)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/rooms')
def rooms():
    room_type = request.args.get('type', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    amenity = request.args.get('amenity', '')

    query = 'SELECT * FROM rooms WHERE 1=1'
    params = []
    if room_type:
        query += ' AND room_type = ?'
        params.append(room_type)
    if min_price:
        query += ' AND price >= ?'
        params.append(float(min_price))
    if max_price:
        query += ' AND price <= ?'
        params.append(float(max_price))
    if amenity:
        query += ' AND amenities LIKE ?'
        params.append(f'%{amenity}%')

    all_rooms = query_db(query, params)
    return render_template('rooms.html', rooms=all_rooms,
                           filters={'type': room_type, 'min_price': min_price,
                                    'max_price': max_price, 'amenity': amenity})


@app.route('/gallery')
def gallery():
    return render_template('gallery.html')


@app.route('/testimonials')
def testimonials_page():
    all_testimonials = query_db('SELECT * FROM testimonials ORDER BY rating DESC')
    avg = query_db('SELECT AVG(rating) as avg FROM testimonials', one=True)
    avg_rating = round(avg['avg'], 1) if avg and avg['avg'] else 5.0
    return render_template('testimonials.html', testimonials=all_testimonials, avg_rating=avg_rating)


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        if not all([name, email, message]):
            flash('Please fill all required fields.', 'danger')
        else:
            execute_db(
                'INSERT INTO contact_messages (name, email, subject, message) VALUES (?, ?, ?, ?)',
                (name, email, subject, message)
            )
            flash('Thank you! Your message has been sent.', 'success')
            return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/search')
def search_availability():
    check_in = request.args.get('check_in', '')
    check_out = request.args.get('check_out', '')
    room_type = request.args.get('type', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    amenity = request.args.get('amenity', '')

    query = 'SELECT * FROM rooms WHERE availability = 1'
    params = []
    if room_type:
        query += ' AND room_type = ?'
        params.append(room_type)
    if min_price:
        query += ' AND price >= ?'
        params.append(float(min_price))
    if max_price:
        query += ' AND price <= ?'
        params.append(float(max_price))
    if amenity:
        query += ' AND amenities LIKE ?'
        params.append(f'%{amenity}%')

    available_rooms = query_db(query, params)

    if check_in and check_out:
        booked = query_db('''
            SELECT room_id, SUM(num_rooms) as booked_count FROM bookings
            WHERE booking_status IN ('confirmed', 'pending')
            AND check_in < ? AND check_out > ?
            GROUP BY room_id
        ''', (check_out, check_in))
        booked_map = {b['room_id']: b['booked_count'] for b in booked}
        filtered = []
        for room in available_rooms:
            booked_count = booked_map.get(room['room_id'], 0)
            if booked_count < room['total_units']:
                filtered.append(dict(room))
        available_rooms = filtered

    return render_template('rooms.html', rooms=available_rooms,
                           filters={'type': room_type, 'min_price': min_price,
                                    'max_price': max_price, 'amenity': amenity,
                                    'check_in': check_in, 'check_out': check_out},
                           search_mode=True)


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not all([name, email, phone, password]):
            flash('All fields are required.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        elif query_db('SELECT customer_id FROM customers WHERE email = ?', (email,), one=True):
            flash('Email already registered.', 'danger')
        else:
            pw_hash = generate_password_hash(password)
            cid = execute_db(
                'INSERT INTO customers (name, email, phone, password_hash) VALUES (?, ?, ?, ?)',
                (name, email, phone, pw_hash)
            )
            send_email(email, 'Welcome to Kumari Residency',
                       email_template('Welcome!', f'<p>Dear {name},</p><p>Thank you for registering at Kumari Residency. We look forward to hosting you!</p>'))
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user_type = request.form.get('user_type', 'customer')

        if user_type == 'admin':
            admin = query_db('SELECT * FROM admins WHERE username = ? OR email = ?', (email, email), one=True)
            if admin and check_password_hash(admin['password_hash'], password):
                session.clear()
                session['admin_id'] = admin['admin_id']
                session['admin_name'] = admin['username']
                flash('Welcome, Admin!', 'success')
                return redirect(url_for('dashboard'))
            flash('Invalid admin credentials.', 'danger')
        else:
            customer = query_db('SELECT * FROM customers WHERE email = ?', (email,), one=True)
            if customer and check_password_hash(customer['password_hash'], password):
                session.clear()
                session['customer_id'] = customer['customer_id']
                session['customer_name'] = customer['name']
                flash(f'Welcome back, {customer["name"]}!', 'success')
                return redirect(url_for('index'))
            flash('Invalid email or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        customer = query_db('SELECT * FROM customers WHERE email = ?', (email,), one=True)
        if customer:
            reset_token = secrets.token_urlsafe(32)
            session[f'reset_{email}'] = reset_token
            send_email(email, 'Password Reset - Kumari Residency',
                       email_template('Password Reset',
                                      f'<p>Click the link below to reset your password:</p>'
                                      f'<p><a href="{url_for("reset_password", email=email, token=reset_token, _external=True)}" '
                                      f'style="color:#c9a227;">Reset Password</a></p>'))
            flash('Password reset link sent to your email.', 'success')
        else:
            flash('If that email exists, a reset link has been sent.', 'info')
        return redirect(url_for('login'))
    return render_template('forgot_password.html')


@app.route('/reset-password/<email>/<token>', methods=['GET', 'POST'])
def reset_password(email, token):
    if session.get(f'reset_{email}') != token:
        flash('Invalid or expired reset link.', 'danger')
        return redirect(url_for('login'))
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if password != confirm or len(password) < 6:
            flash('Passwords must match and be at least 6 characters.', 'danger')
        else:
            execute_db('UPDATE customers SET password_hash = ? WHERE email = ?',
                       (generate_password_hash(password), email))
            session.pop(f'reset_{email}', None)
            flash('Password updated successfully!', 'success')
            return redirect(url_for('login'))
    return render_template('reset_password.html', email=email, token=token)


# ---------------------------------------------------------------------------
# Booking routes
# ---------------------------------------------------------------------------

@app.route('/booking')
@app.route('/booking/<int:room_id>')
def booking(room_id=None):
    room = None
    if room_id:
        room = query_db('SELECT * FROM rooms WHERE room_id = ?', (room_id,), one=True)
    all_rooms = query_db('SELECT * FROM rooms WHERE availability = 1')
    return render_template('booking.html', room=room, rooms=all_rooms,
                           services=SERVICE_CHARGES, gst_rate=GST_RATE * 100)


@app.route('/booking/submit', methods=['POST'])
def submit_booking():
    room_id = request.form.get('room_id')
    room = query_db('SELECT * FROM rooms WHERE room_id = ?', (room_id,), one=True)
    if not room:
        flash('Invalid room selected.', 'danger')
        return redirect(url_for('rooms'))

    check_in = request.form.get('check_in')
    check_out = request.form.get('check_out')
    today = date.today().isoformat()

    if check_in < today:
        flash('Check-in date cannot be in the past.', 'danger')
        return redirect(url_for('booking', room_id=room_id))
    if check_out <= check_in:
        flash('Check-out must be after check-in.', 'danger')
        return redirect(url_for('booking', room_id=room_id))

    num_rooms = int(request.form.get('num_rooms', 1))
    adults = int(request.form.get('adults', 1))
    children = int(request.form.get('children', 0))

    services = {
        'airport_pickup': request.form.get('airport_pickup') == 'on',
        'breakfast': request.form.get('breakfast') == 'on',
        'pool_access': request.form.get('pool_access') == 'on',
        'spa_service': request.form.get('spa_service') == 'on',
        'extra_bed': request.form.get('extra_bed') == 'on',
    }

    nights, subtotal, gst, total = calculate_booking_amount(
        room['price'], check_in, check_out, num_rooms, services
    )

    customer_id = session.get('customer_id')
    if not customer_id:
        email = request.form.get('email', '').strip().lower()
        existing = query_db('SELECT customer_id FROM customers WHERE email = ?', (email,), one=True)
        if existing:
            customer_id = existing['customer_id']
            execute_db('''UPDATE customers SET name=?, phone=?, gender=?, date_of_birth=?,
                address=?, city=?, state=?, country=? WHERE customer_id=?''',
                (request.form.get('full_name'), request.form.get('mobile'), request.form.get('gender'),
                 request.form.get('dob'), request.form.get('address'), request.form.get('city'),
                 request.form.get('state'), request.form.get('country'), customer_id))
        else:
            temp_pass = secrets.token_urlsafe(8)
            customer_id = execute_db(
                '''INSERT INTO customers (name, email, phone, password_hash, gender, date_of_birth,
                   address, city, state, country) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (request.form.get('full_name'), email, request.form.get('mobile'),
                 generate_password_hash(temp_pass), request.form.get('gender'),
                 request.form.get('dob'), request.form.get('address'), request.form.get('city'),
                 request.form.get('state'), request.form.get('country'))
            )

    booking_id = execute_db('''
        INSERT INTO bookings (customer_id, room_id, check_in, check_out, adults, children,
            num_rooms, guests, amount, gst, total_amount, booking_status, special_requests,
            airport_pickup, breakfast, pool_access, spa_service, extra_bed)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?)
    ''', (customer_id, room_id, check_in, check_out, adults, children, num_rooms,
          adults + children, subtotal, gst, total, request.form.get('special_requests'),
          int(services['airport_pickup']), int(services['breakfast']), int(services['pool_access']),
          int(services['spa_service']), int(services['extra_bed'])))

    session['pending_booking_id'] = booking_id
    session['booking_summary'] = {
        'nights': nights, 'subtotal': subtotal, 'gst': gst, 'total': total,
        'room_name': room['room_name'], 'room_price': room['price']
    }
    return redirect(url_for('payment'))


@app.route('/payment')
def payment():
    booking_id = session.get('pending_booking_id')
    if not booking_id:
        flash('No pending booking found.', 'warning')
        return redirect(url_for('rooms'))
    summary = session.get('booking_summary', {})
    booking_data = query_db('''
        SELECT b.*, c.name, c.email, r.room_name, r.room_type
        FROM bookings b JOIN customers c ON b.customer_id = c.customer_id
        JOIN rooms r ON b.room_id = r.room_id WHERE b.booking_id = ?
    ''', (booking_id,), one=True)
    return render_template('payment.html', booking=booking_data, summary=summary)


@app.route('/payment/process', methods=['POST'])
def process_payment():
    booking_id = session.get('pending_booking_id')
    if not booking_id:
        return redirect(url_for('payment_failure'))

    method = request.form.get('payment_method', 'credit_card')
    txn_id = generate_transaction_id()

    # Simulate payment processing (90% success rate for demo)
    import random
    success = random.random() > 0.1

    status = 'completed' if success else 'failed'
    amount = session.get('booking_summary', {}).get('total', 0)

    execute_db('''
        INSERT INTO payments (booking_id, payment_method, payment_status, transaction_id, amount)
        VALUES (?, ?, ?, ?, ?)
    ''', (booking_id, method, status, txn_id, amount))

    if success:
        execute_db("UPDATE bookings SET booking_status = 'confirmed' WHERE booking_id = ?", (booking_id,))
        booking = query_db('''
            SELECT b.*, c.name, c.email, r.room_name FROM bookings b
            JOIN customers c ON b.customer_id = c.customer_id
            JOIN rooms r ON b.room_id = r.room_id WHERE b.booking_id = ?
        ''', (booking_id,), one=True)
        send_email(booking['email'], 'Booking Confirmation - Kumari Residency',
                   email_template('Booking Confirmed!',
                                  f'<p>Dear {booking["name"]},</p>'
                                  f'<p>Your booking #{booking_id} for {booking["room_name"]} is confirmed.</p>'
                                  f'<p>Check-in: {booking["check_in"]} | Check-out: {booking["check_out"]}</p>'
                                  f'<p>Total: ₹{booking["total_amount"]:,.2f}</p>'))
        send_email(booking['email'], 'Payment Confirmation - Kumari Residency',
                   email_template('Payment Received',
                                  f'<p>Payment of ₹{amount:,.2f} received via {method.replace("_", " ").title()}.</p>'
                                  f'<p>Transaction ID: {txn_id}</p>'))
        session['completed_booking_id'] = booking_id
        session.pop('pending_booking_id', None)
        return redirect(url_for('payment_success'))
    else:
        execute_db("UPDATE bookings SET booking_status = 'cancelled' WHERE booking_id = ?", (booking_id,))
        return redirect(url_for('payment_failure'))


@app.route('/payment/success')
def payment_success():
    booking_id = session.get('completed_booking_id')
    if not booking_id:
        return redirect(url_for('index'))
    booking = query_db('''
        SELECT b.*, c.name, c.email, c.phone, r.room_name, r.room_type, p.payment_method, p.transaction_id
        FROM bookings b JOIN customers c ON b.customer_id = c.customer_id
        JOIN rooms r ON b.room_id = r.room_id
        LEFT JOIN payments p ON b.booking_id = p.booking_id
        WHERE b.booking_id = ? ORDER BY p.payment_id DESC LIMIT 1
    ''', (booking_id,), one=True)
    return render_template('payment_success.html', booking=booking)


@app.route('/payment/failure')
def payment_failure():
    return render_template('payment_failure.html')


@app.route('/invoice/<int:booking_id>')
def invoice(booking_id):
    booking = query_db('''
        SELECT b.*, c.name, c.email, c.phone, c.address, c.city, c.state, c.country,
               r.room_name, r.room_type, r.price, p.payment_method, p.payment_status, p.transaction_id
        FROM bookings b JOIN customers c ON b.customer_id = c.customer_id
        JOIN rooms r ON b.room_id = r.room_id
        LEFT JOIN payments p ON b.booking_id = p.booking_id
        WHERE b.booking_id = ?
    ''', (booking_id,), one=True)
    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('index'))
    nights = max((datetime.strptime(booking['check_out'], '%Y-%m-%d') -
                  datetime.strptime(booking['check_in'], '%Y-%m-%d')).days, 1)
    return render_template('invoice.html', booking=booking, nights=nights)


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    data = request.get_json()
    room = query_db('SELECT price FROM rooms WHERE room_id = ?', (data.get('room_id'),), one=True)
    if not room:
        return jsonify({'error': 'Room not found'}), 404
    services = {k: data.get(k, False) for k in SERVICE_CHARGES}
    nights, subtotal, gst, total = calculate_booking_amount(
        room['price'], data.get('check_in'), data.get('check_out'),
        int(data.get('num_rooms', 1)), services
    )
    return jsonify({'nights': nights, 'subtotal': subtotal, 'gst': gst, 'total': total})


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------

@app.route('/dashboard')
@admin_required
def dashboard():
    stats = {
        'total_bookings': query_db('SELECT COUNT(*) as c FROM bookings', one=True)['c'],
        'total_revenue': query_db("SELECT COALESCE(SUM(amount),0) as s FROM payments WHERE payment_status='completed'", one=True)['s'],
        'available_rooms': query_db('SELECT COALESCE(SUM(total_units),0) as s FROM rooms WHERE availability=1', one=True)['s'],
        'occupied': query_db("SELECT COUNT(*) as c FROM bookings WHERE booking_status='confirmed' AND check_in <= date('now') AND check_out >= date('now')", one=True)['c'],
    }
    recent_bookings = query_db('''
        SELECT b.*, c.name, r.room_name FROM bookings b
        JOIN customers c ON b.customer_id = c.customer_id
        JOIN rooms r ON b.room_id = r.room_id ORDER BY b.created_at DESC LIMIT 10
    ''')
    monthly = query_db('''
        SELECT strftime('%Y-%m', created_at) as month, COUNT(*) as bookings, SUM(total_amount) as revenue
        FROM bookings WHERE booking_status = 'confirmed'
        GROUP BY month ORDER BY month DESC LIMIT 6
    ''')
    all_rooms = query_db('SELECT * FROM rooms')
    customers = query_db('SELECT * FROM customers ORDER BY created_at DESC LIMIT 20')
    payments = query_db('''
        SELECT p.*, b.booking_id, c.name FROM payments p
        JOIN bookings b ON p.booking_id = b.booking_id
        JOIN customers c ON b.customer_id = c.customer_id ORDER BY p.transaction_date DESC LIMIT 20
    ''')
    return render_template('dashboard.html', stats=stats, bookings=recent_bookings,
                           monthly=monthly, rooms=all_rooms, customers=customers, payments=payments)


@app.route('/admin/rooms/add', methods=['POST'])
@admin_required
def admin_add_room():
    execute_db('''
        INSERT INTO rooms (room_name, room_type, price, availability, total_units, description, features, image_url, amenities)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (request.form['room_name'], request.form['room_type'], float(request.form['price']),
          int(request.form.get('availability', 1)), int(request.form.get('total_units', 5)),
          request.form.get('description', ''), request.form.get('features', ''),
          request.form.get('image_url', 'deluxe.jpg'), request.form.get('amenities', '')))
    flash('Room added successfully.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/admin/rooms/edit/<int:room_id>', methods=['POST'])
@admin_required
def admin_edit_room(room_id):
    execute_db('''
        UPDATE rooms SET room_name=?, room_type=?, price=?, availability=?, total_units=?,
        description=?, features=?, amenities=? WHERE room_id=?
    ''', (request.form['room_name'], request.form['room_type'], float(request.form['price']),
          int(request.form.get('availability', 1)), int(request.form.get('total_units', 5)),
          request.form.get('description', ''), request.form.get('features', ''),
          request.form.get('amenities', ''), room_id))
    flash('Room updated.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/admin/rooms/delete/<int:room_id>', methods=['POST'])
@admin_required
def admin_delete_room(room_id):
    execute_db('DELETE FROM rooms WHERE room_id = ?', (room_id,))
    flash('Room deleted.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/admin/bookings/cancel/<int:booking_id>', methods=['POST'])
@admin_required
def admin_cancel_booking(booking_id):
    execute_db("UPDATE bookings SET booking_status = 'cancelled' WHERE booking_id = ?", (booking_id,))
    booking = query_db('SELECT c.email, c.name FROM bookings b JOIN customers c ON b.customer_id = c.customer_id WHERE b.booking_id = ?', (booking_id,), one=True)
    if booking:
        send_email(booking['email'], 'Booking Cancelled - Kumari Residency',
                   email_template('Booking Cancelled', f'<p>Dear {booking["name"]},</p><p>Your booking #{booking_id} has been cancelled.</p>'))
    flash('Booking cancelled.', 'success')
    return redirect(url_for('dashboard'))


# ---------------------------------------------------------------------------
# Init & run
# ---------------------------------------------------------------------------

with app.app_context():
    if not os.path.exists(DATABASE):
        init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
