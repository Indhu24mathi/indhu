-- Kumari Residency Database Schema

CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    password_hash TEXT NOT NULL,
    gender TEXT,
    date_of_birth TEXT,
    address TEXT,
    city TEXT,
    state TEXT,
    country TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rooms (
    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_name TEXT NOT NULL,
    room_type TEXT NOT NULL,
    price REAL NOT NULL,
    availability INTEGER DEFAULT 1,
    total_units INTEGER DEFAULT 5,
    description TEXT,
    features TEXT,
    image_url TEXT,
    amenities TEXT
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    adults INTEGER DEFAULT 1,
    children INTEGER DEFAULT 0,
    num_rooms INTEGER DEFAULT 1,
    guests INTEGER DEFAULT 1,
    amount REAL NOT NULL,
    gst REAL DEFAULT 0,
    total_amount REAL NOT NULL,
    booking_status TEXT DEFAULT 'pending',
    special_requests TEXT,
    airport_pickup INTEGER DEFAULT 0,
    breakfast INTEGER DEFAULT 0,
    pool_access INTEGER DEFAULT 0,
    spa_service INTEGER DEFAULT 0,
    extra_bed INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (room_id) REFERENCES rooms(room_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    payment_method TEXT NOT NULL,
    payment_status TEXT DEFAULT 'pending',
    transaction_id TEXT,
    amount REAL NOT NULL,
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
);

CREATE TABLE IF NOT EXISTS testimonials (
    testimonial_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL,
    rating INTEGER NOT NULL,
    review TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contact_messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    subject TEXT,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Default admin (password: admin123)
INSERT OR IGNORE INTO admins (admin_id, username, password_hash, email)
VALUES (1, 'admin', 'scrypt:32768:8:1$placeholder$placeholder', 'admin@kumariresidency.com');

-- Default rooms
INSERT OR IGNORE INTO rooms (room_id, room_name, room_type, price, availability, total_units, description, features, image_url, amenities)
VALUES
(1, 'Deluxe Room', 'Deluxe Room', 4500, 1, 10,
 'Elegant comfort with garden views and premium amenities.',
 'King Bed, Smart TV, Mini Bar, Wi-Fi, Air Conditioning, Room Service',
 'deluxe.jpg', 'wifi,tv,minibar,ac'),

(2, 'Premium Room', 'Premium Room', 7500, 1, 8,
 'Spacious luxury with panoramic resort views.',
 'King Bed, Balcony, Smart TV, Mini Bar, Wi-Fi, Bathtub, Room Service',
 'premium.jpg', 'wifi,tv,minibar,ac,balcony,bathtub'),

(3, 'Family Suite', 'Family Suite', 12000, 1, 6,
 'Perfect for families with separate living area.',
 '2 Bedrooms, Living Room, Kitchenette, Smart TV, Wi-Fi, 2 Bathrooms',
 'family.jpg', 'wifi,tv,kitchen,family'),

(4, 'Luxury Villa', 'Luxury Villa', 25000, 1, 4,
 'Ultimate privacy with private pool and butler service.',
 'Private Pool, Butler Service, 3 Bedrooms, Full Kitchen, Jacuzzi, Garden',
 'villa.jpg', 'wifi,pool,butler,jacuzzi,kitchen');

-- Sample testimonials
INSERT OR IGNORE INTO testimonials (testimonial_id, customer_name, rating, review)
VALUES
(1, 'Priya Sharma', 5, 'An absolutely magical experience! The Luxury Villa exceeded all expectations.'),
(2, 'Rajesh Kumar', 5, 'Outstanding service and breathtaking views. Will definitely return!'),
(3, 'Ananya Patel', 4, 'Beautiful resort with world-class amenities. The spa was incredible.'),
(4, 'Michael Chen', 5, 'Perfect honeymoon destination. Every detail was thoughtfully curated.');
