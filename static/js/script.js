/**
 * Kumari Residency - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {
    initNavigation();
    initScrollEffects();
    initDateValidation();
    initBookingForm();
    initPaymentForm();
    autoHideFlash();
});

/* Navigation */
function initNavigation() {
    const header = document.getElementById('header');
    const navToggle = document.getElementById('navToggle');
    const navMenu = document.getElementById('navMenu');

    window.addEventListener('scroll', function () {
        if (header) {
            header.classList.toggle('scrolled', window.scrollY > 50);
        }
    });

    if (navToggle && navMenu) {
        navToggle.addEventListener('click', function () {
            navMenu.classList.toggle('active');
            navToggle.classList.toggle('active');
        });

        navMenu.querySelectorAll('.nav-link').forEach(function (link) {
            link.addEventListener('click', function () {
                navMenu.classList.remove('active');
                navToggle.classList.remove('active');
            });
        });
    }
}

/* Scroll animations */
function initScrollEffects() {
    const elements = document.querySelectorAll('.animate-on-scroll');
    if (!elements.length) return;

    const observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

    elements.forEach(function (el) { observer.observe(el); });
}

/* Date validation - prevent past dates */
function initDateValidation() {
    const today = new Date().toISOString().split('T')[0];

    ['check_in', 'check_out', 'searchCheckIn', 'searchCheckOut'].forEach(function (id) {
        const el = document.getElementById(id);
        if (el) {
            el.setAttribute('min', today);
        }
    });

    const checkIn = document.getElementById('check_in');
    const checkOut = document.getElementById('check_out');

    if (checkIn && checkOut) {
        checkIn.addEventListener('change', function () {
            const nextDay = new Date(checkIn.value);
            nextDay.setDate(nextDay.getDate() + 1);
            checkOut.setAttribute('min', nextDay.toISOString().split('T')[0]);
            if (checkOut.value && checkOut.value <= checkIn.value) {
                checkOut.value = nextDay.toISOString().split('T')[0];
            }
            updateBillSummary();
        });
        checkOut.addEventListener('change', updateBillSummary);
    }

    const searchCheckIn = document.getElementById('searchCheckIn');
    const searchCheckOut = document.getElementById('searchCheckOut');
    if (searchCheckIn && searchCheckOut) {
        searchCheckIn.addEventListener('change', function () {
            const nextDay = new Date(searchCheckIn.value);
            nextDay.setDate(nextDay.getDate() + 1);
            searchCheckOut.setAttribute('min', nextDay.toISOString().split('T')[0]);
        });
    }
}

/* Validation helpers */
function validateEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function validateMobile(mobile) {
    return /^[+]?[\d\s-]{10,15}$/.test(mobile.replace(/\s/g, ''));
}

function showError(input, message) {
    input.classList.add('error');
    const errorEl = input.parentElement.querySelector('.error-msg');
    if (errorEl) errorEl.textContent = message;
}

function clearError(input) {
    input.classList.remove('error');
    const errorEl = input.parentElement.querySelector('.error-msg');
    if (errorEl) errorEl.textContent = '';
}

/* Booking form */
function initBookingForm() {
    const form = document.getElementById('bookingForm');
    if (!form) return;

    const fieldsToWatch = ['room_id', 'num_rooms', 'check_in', 'check_out'];
    fieldsToWatch.forEach(function (id) {
        const el = document.getElementById(id);
        if (el) el.addEventListener('change', updateBillSummary);
    });

    document.querySelectorAll('.service-checkbox input').forEach(function (cb) {
        cb.addEventListener('change', updateBillSummary);
    });

    form.addEventListener('submit', function (e) {
        let valid = true;

        const fullName = document.getElementById('full_name');
        if (!fullName.value.trim()) { showError(fullName, 'Full name is required'); valid = false; }
        else clearError(fullName);

        const email = document.getElementById('email');
        if (!validateEmail(email.value)) { showError(email, 'Valid email is required'); valid = false; }
        else clearError(email);

        const mobile = document.getElementById('mobile');
        if (!validateMobile(mobile.value)) { showError(mobile, 'Valid mobile number required (10-15 digits)'); valid = false; }
        else clearError(mobile);

        const checkIn = document.getElementById('check_in');
        const checkOut = document.getElementById('check_out');
        const today = new Date().toISOString().split('T')[0];

        if (!checkIn.value || checkIn.value < today) {
            showError(checkIn, 'Check-in cannot be in the past');
            valid = false;
        } else clearError(checkIn);

        if (!checkOut.value || checkOut.value <= checkIn.value) {
            showError(checkOut, 'Check-out must be after check-in');
            valid = false;
        } else clearError(checkOut);

        const roomId = document.getElementById('room_id');
        if (!roomId.value) { showError(roomId, 'Please select a room'); valid = false; }
        else clearError(roomId);

        ['gender', 'dob', 'address', 'city', 'state', 'country'].forEach(function (id) {
            const el = document.getElementById(id);
            if (el && !el.value.trim()) {
                showError(el, 'This field is required');
                valid = false;
            } else if (el) clearError(el);
        });

        if (!valid) {
            e.preventDefault();
            const firstError = form.querySelector('.error');
            if (firstError) firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    });

    updateBillSummary();
}

function updateBillSummary() {
    const roomSelect = document.getElementById('room_id');
    const checkIn = document.getElementById('check_in');
    const checkOut = document.getElementById('check_out');
    const numRooms = document.getElementById('num_rooms');

    if (!roomSelect || !roomSelect.value || !checkIn || !checkOut) return;
    if (!checkIn.value || !checkOut.value) return;

    const selectedOption = roomSelect.options[roomSelect.selectedIndex];
    const price = parseFloat(selectedOption.dataset.price) || 0;
    const rooms = parseInt(numRooms?.value || 1);

    const d1 = new Date(checkIn.value);
    const d2 = new Date(checkOut.value);
    const nights = Math.max(Math.ceil((d2 - d1) / (1000 * 60 * 60 * 24)), 1);

    let servicesTotal = 0;
    const charges = window.SERVICE_CHARGES || {};
    if (document.getElementById('airport_pickup')?.checked) servicesTotal += charges.airport_pickup || 1500;
    if (document.getElementById('breakfast')?.checked) servicesTotal += (charges.breakfast || 800) * nights;
    if (document.getElementById('pool_access')?.checked) servicesTotal += charges.pool_access || 500;
    if (document.getElementById('spa_service')?.checked) servicesTotal += charges.spa_service || 2500;
    if (document.getElementById('extra_bed')?.checked) servicesTotal += (charges.extra_bed || 1200) * nights;

    const roomTotal = price * nights * rooms;
    const subtotal = roomTotal + servicesTotal;
    const gstRate = window.GST_RATE || 0.18;
    const gst = Math.round(subtotal * gstRate * 100) / 100;
    const total = Math.round((subtotal + gst) * 100) / 100;

    const fmt = function (n) { return '₹' + n.toLocaleString('en-IN', { minimumFractionDigits: 0 }); };

    const el = function (id) { return document.getElementById(id); };
    if (el('billRoomRate')) el('billRoomRate').textContent = fmt(roomTotal);
    if (el('billNights')) el('billNights').textContent = nights;
    if (el('billServices')) el('billServices').textContent = fmt(servicesTotal);
    if (el('billSubtotal')) el('billSubtotal').textContent = fmt(subtotal);
    if (el('billGst')) el('billGst').textContent = fmt(gst);
    if (el('billTotal')) el('billTotal').textContent = fmt(total);
}

/* Payment form validation */
function initPaymentForm() {
    const form = document.getElementById('paymentForm');
    if (!form) return;

    const cardNumber = document.getElementById('card_number');
    if (cardNumber) {
        cardNumber.addEventListener('input', function () {
            let val = this.value.replace(/\D/g, '').substring(0, 16);
            this.value = val.replace(/(.{4})/g, '$1 ').trim();
        });
    }

    const expiry = document.getElementById('expiry');
    if (expiry) {
        expiry.addEventListener('input', function () {
            let val = this.value.replace(/\D/g, '').substring(0, 4);
            if (val.length >= 2) val = val.substring(0, 2) + '/' + val.substring(2);
            this.value = val;
        });
    }

    form.addEventListener('submit', function (e) {
        const method = document.querySelector('input[name="payment_method"]:checked')?.value;

        if (method === 'credit_card' || method === 'debit_card') {
            const holder = document.getElementById('card_holder');
            const number = document.getElementById('card_number');
            const exp = document.getElementById('expiry');
            const cvv = document.getElementById('cvv');

            if (!holder?.value.trim() || !number?.value.replace(/\s/g, '').match(/^\d{16}$/) ||
                !exp?.value.match(/^\d{2}\/\d{2}$/) || !cvv?.value.match(/^\d{3,4}$/)) {
                e.preventDefault();
                alert('Please fill in valid card details.');
            }
        } else if (method === 'upi') {
            const upi = document.getElementById('upi_id');
            if (!upi?.value.match(/^[\w.-]+@[\w]+$/)) {
                e.preventDefault();
                alert('Please enter a valid UPI ID (e.g., name@upi).');
            }
        }
    });
}

/* Auto-hide flash messages */
function autoHideFlash() {
    document.querySelectorAll('.flash').forEach(function (flash) {
        setTimeout(function () {
            flash.style.opacity = '0';
            flash.style.transform = 'translateX(100%)';
            flash.style.transition = 'all 0.5s ease';
            setTimeout(function () { flash.remove(); }, 500);
        }, 5000);
    });
}

/* Card number formatting utility */
function formatCardNumber(input) {
    input.addEventListener('input', function () {
        this.value = this.value.replace(/\D/g, '')
            .replace(/(.{4})/g, '$1 ')
            .trim()
            .substring(0, 19);
    });
}
