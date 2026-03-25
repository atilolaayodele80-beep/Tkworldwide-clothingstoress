from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import requests

app = Flask(__name__)
app.secret_key = "tk_worldwide_secret_2026"

# ================== PAYSTACK KEYS (CHANGE AFTER DEPLOYMENT) ==================
PAYSTACK_PUBLIC_KEY = "pk_test_your_public_key_here"
PAYSTACK_SECRET_KEY = "sk_test_your_secret_key_here"

def get_db():
    db = sqlite3.connect('tk_worldwide.db')
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            designer TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            sizes TEXT NOT NULL,
            colors TEXT NOT NULL,
            stock INTEGER NOT NULL,
            description TEXT,
            image_url TEXT
        );
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            quantity INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total REAL,
            address TEXT,
            status TEXT DEFAULT 'Processing',
            date TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER
        );
    ''')
    db.commit()

    # Create Admin Account
    if not db.execute("SELECT 1 FROM users WHERE username = 'atilola'").fetchone():
        db.execute("INSERT INTO users (username, email, password, is_admin) VALUES (?,?,?,1)",
                   ('atilola', 'atilola@example.com', generate_password_hash('admin123'), 1))
        db.commit()

    # Sample Products
    if not db.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
        samples = [
            ("Adire Silk Maxi Gown", "Tosin Fashola", 45000, "Women", "S,M,L,XL", "Indigo,Coral,Gold", 15, "Elegant hand-dyed adire silk", "https://picsum.photos/id/1015/600/800"),
            ("Beaded Lace Boubou", "Lisa Folawiyo", 65000, "Women", "M,L", "Teal,Magenta", 10, "Luxury beaded lace", "https://picsum.photos/id/1027/600/800"),
            ("Luxury Senator Set", "Mai Atafo", 85000, "Men", "M,L,XL", "Navy,Gold", 8, "Modern senator", "https://picsum.photos/id/201/600/800"),
            ("Grand Agbada", "Onalaja", 95000, "Men", "L,XL", "Black,Burgundy", 6, "Embroidered agbada", "https://picsum.photos/id/211/600/800"),
            ("Premium Adire Fabric (6 yards)", "Traditional Weavers", 12000, "Materials", "One Size", "Indigo,White", 50, "Authentic hand-dyed", "https://picsum.photos/id/301/600/800"),
            ("Aso-Oke Stripes", "Yoruba Weavers", 18000, "Materials", "One Size", "Gold,Green", 30, "Handwoven aso-oke", "https://picsum.photos/id/311/600/800"),
            ("Mini Ankara Gown", "Vivelle Kids", 8500, "Kids", "2-12 years", "Pink,Yellow", 20, "Cute girls Ankara", "https://picsum.photos/id/401/600/800"),
            ("Boys Kaftan Set", "Little Naija", 9500, "Kids", "4-14 years", "Blue,White", 18, "Traditional boys outfit", "https://picsum.photos/id/411/600/800"),
        ]
        for p in samples:
            db.execute('''INSERT INTO products (name,designer,price,category,sizes,colors,stock,description,image_url)
                          VALUES (?,?,?,?,?,?,?,?,?)''', p)
        db.commit()

init_db()

def get_current_user():
    if 'user_id' in session:
        return get_db().execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    return None

# ====================== ROUTES ======================
@app.route('/')
def home():
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    return render_template_string(HTML_TEMPLATE, page='home', products=products, title="Featured Collection", user=get_current_user())

@app.route('/search')
def search():
    q = request.args.get('q', '')
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE name LIKE ? OR designer LIKE ? OR category LIKE ?", 
                          (f'%{q}%', f'%{q}%', f'%{q}%')).fetchall()
    return render_template_string(HTML_TEMPLATE, page='search', products=products, title=f"Search: {q}", query=q, user=get_current_user())

@app.route('/women')
def women():
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE category='Women'").fetchall()
    return render_template_string(HTML_TEMPLATE, page='category', products=products, title="Women’s Clothing", user=get_current_user())

@app.route('/men')
def men():
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE category='Men'").fetchall()
    return render_template_string(HTML_TEMPLATE, page='category', products=products, title="Men’s Clothing", user=get_current_user())

@app.route('/materials')
def materials():
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE category='Materials'").fetchall()
    return render_template_string(HTML_TEMPLATE, page='category', products=products, title="Fabrics & Materials", user=get_current_user())

@app.route('/kids')
def kids():
    db = get_db()
    products = db.execute("SELECT * FROM products WHERE category='Kids'").fetchall()
    return render_template_string(HTML_TEMPLATE, page='category', products=products, title="Children’s Wear", user=get_current_user())

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        db = get_db()
        try:
            db.execute("INSERT INTO users (username, email, password) VALUES (?,?,?)",
                       (username, email, generate_password_hash(password)))
            db.commit()
            flash("🎉 Registration successful! Please login.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("❌ Username or email already exists!", "danger")
    return render_template_string(HTML_TEMPLATE, page='register', user=get_current_user())

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = bool(user['is_admin'])
            flash(f"Welcome back, {user['username']} 👋", "success")
            return redirect(url_for('home'))
        flash("❌ Invalid username or password", "danger")
    return render_template_string(HTML_TEMPLATE, page='login', user=get_current_user())

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out", "success")
    return redirect(url_for('home'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = get_current_user()
    if request.method == 'POST':
        new_email = request.form['email']
        db = get_db()
        db.execute("UPDATE users SET email = ? WHERE id = ?", (new_email, session['user_id']))
        db.commit()
        flash("Profile updated successfully!", "success")
    return render_template_string(HTML_TEMPLATE, page='profile', user=user)

@app.route('/wishlist')
def wishlist():
    if 'user_id' not in session:
        flash("Please login to view wishlist", "danger")
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('''SELECT p.* FROM wishlist w 
                          JOIN products p ON w.product_id = p.id 
                          WHERE w.user_id = ?''', (session['user_id'],)).fetchall()
    return render_template_string(HTML_TEMPLATE, page='wishlist', wishlist_items=items, user=get_current_user())

@app.route('/add_to_wishlist/<int:pid>')
def add_to_wishlist(pid):
    if 'user_id' not in session:
        flash("Please login first", "danger")
        return redirect(url_for('login'))
    db = get_db()
    db.execute("INSERT OR IGNORE INTO wishlist (user_id, product_id) VALUES (?,?)", (session['user_id'], pid))
    db.commit()
    flash("❤️ Added to wishlist!", "success")
    return redirect(request.referrer or url_for('home'))

@app.route('/remove_from_wishlist/<int:pid>')
def remove_from_wishlist(pid):
    if 'user_id' in session:
        db = get_db()
        db.execute("DELETE FROM wishlist WHERE user_id = ? AND product_id = ?", (session['user_id'], pid))
        db.commit()
        flash("Removed from wishlist", "success")
    return redirect(url_for('wishlist'))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('''SELECT p.*, c.quantity FROM cart c 
                          JOIN products p ON c.product_id = p.id 
                          WHERE c.user_id = ?''', (session['user_id'],)).fetchall()
    total = sum(item['price'] * item['quantity'] for item in items)
    return render_template_string(HTML_TEMPLATE, page='cart', cart_items=items, total=total, user=get_current_user())

@app.route('/add_to_cart/<int:pid>', methods=['POST'])
def add_to_cart(pid):
    if 'user_id' not in session:
        flash("Please login to add to cart", "danger")
        return redirect(url_for('login'))
    qty = int(request.form.get('quantity', 1))
    db = get_db()
    db.execute("""INSERT INTO cart (user_id, product_id, quantity) 
                  VALUES (?,?,?) ON CONFLICT(user_id,product_id) 
                  DO UPDATE SET quantity = quantity + ?""",
               (session['user_id'], pid, qty, qty))
    db.commit()
    flash("🛒 Added to cart!", "success")
    return redirect(request.referrer or url_for('home'))

@app.route('/paystack/checkout', methods=['POST'])
def paystack_checkout():
    if 'user_id' not in session:
        flash("Please login first", "danger")
        return redirect(url_for('login'))
    address = request.form.get('address', 'Lagos, Nigeria')
    db = get_db()
    items = db.execute('''SELECT p.id as pid, p.price, p.name, c.quantity 
                          FROM cart c JOIN products p ON c.product_id = p.id 
                          WHERE c.user_id = ?''', (session['user_id'],)).fetchall()
    if not items:
        flash("Cart is empty", "danger")
        return redirect(url_for('cart'))
    total = sum(item['price'] * item['quantity'] for item in items)
    email = get_current_user()['email']

    headers = {"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}", "Content-Type": "application/json"}
    data = {
        "email": email,
        "amount": int(total * 100),
        "currency": "NGN",
        "callback_url": request.host_url.rstrip('/') + "/paystack/verify",
        "metadata": {"user_id": session['user_id'], "address": address, "cart": [dict(i) for i in items]}
    }
    resp = requests.post("https://api.paystack.co/transaction/initialize", json=data, headers=headers)
    if resp.status_code == 200 and resp.json()['status']:
        return redirect(resp.json()['data']['authorization_url'])
    flash("Payment initialization failed", "danger")
    return redirect(url_for('cart'))

@app.route('/paystack/verify')
def paystack_verify():
    ref = request.args.get('reference')
    if not ref:
        flash("No reference provided", "danger")
        return redirect(url_for('cart'))
    headers = {"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}"}
    resp = requests.get(f"https://api.paystack.co/transaction/verify/{ref}", headers=headers).json()
    if resp['status'] and resp['data']['status'] == 'success':
        meta = resp['data']['metadata']
        total = resp['data']['amount'] / 100
        db = get_db()
        cur = db.execute("INSERT INTO orders (user_id, total, address, status) VALUES (?,?,?,'Paid')",
                         (meta['user_id'], total, meta['address']))
        order_id = cur.lastrowid
        for item in meta.get('cart', []):
            db.execute("INSERT INTO order_items (order_id, product_id, quantity) VALUES (?,?,?)",
                       (order_id, item['pid'], item['quantity']))
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (item['quantity'], item['pid']))
        db.execute("DELETE FROM cart WHERE user_id = ?", (meta['user_id'],))
        db.commit()
        flash(f"🎉 Payment successful! Order #{order_id} confirmed.", "success")
        return redirect(url_for('orders'))
    flash("Payment failed or was cancelled", "danger")
    return redirect(url_for('cart'))

@app.route('/orders')
def orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    my_orders = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY date DESC", (session['user_id'],)).fetchall()
    return render_template_string(HTML_TEMPLATE, page='orders', orders=my_orders, user=get_current_user())

@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'):
        flash("🔒 Admin access only!", "danger")
        return redirect(url_for('home'))
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    return render_template_string(HTML_TEMPLATE, page='admin', products=products, user=get_current_user())

@app.route('/admin/product/add', methods=['POST'])
def admin_add_product():
    if not session.get('is_admin'): return redirect(url_for('home'))
    db = get_db()
    db.execute('''INSERT INTO products (name,designer,price,category,sizes,colors,stock,description,image_url)
                  VALUES (?,?,?,?,?,?,?,?,?)''', (
        request.form['name'], request.form['designer'], float(request.form['price']),
        request.form['category'], request.form['sizes'], request.form['colors'],
        int(request.form['stock']), request.form.get('description',''), request.form['image_url']
    ))
    db.commit()
    flash("✅ Product added successfully!", "success")
    return redirect(url_for('admin_panel'))

# ====================== HTML TEMPLATE ======================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TK Worldwide Clothing • {{ title or 'Global Style, Timeless Fashion' }}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" rel="stylesheet">
    <style>
        :root { --bg: #0a0a0a; --card: #1a1a1a; --gold: #d4af77; --neon-pink: #ff2d95; --teal: #00f5d4; }
        body { background: var(--bg); color: #f0f0f0; }
        .navbar { background: rgba(10,10,10,0.95) !important; backdrop-filter: blur(12px); border-bottom: 1px solid rgba(212,175,119,0.3); }
        .hero { background: linear-gradient(rgba(10,10,10,0.85), rgba(10,10,10,0.85)), url('https://picsum.photos/id/1015/2000/1200') center/cover; height: 65vh; display: flex; align-items: center; }
        .product-card { background: var(--card); border: 1px solid rgba(212,175,119,0.2); transition: all 0.4s; }
        .product-card:hover { transform: translateY(-15px) scale(1.03); box-shadow: 0 20px 40px rgba(212,175,119,0.3), 0 0 30px rgba(255,45,149,0.25); border-color: var(--gold); }
        .btn-gold { background: linear-gradient(90deg, var(--gold), #f0d090); color: #0a0a0a; font-weight: bold; }
        .btn-gold:hover { transform: scale(1.05); }
    </style>
</head>
<body>

<nav class="navbar navbar-expand-lg navbar-dark fixed-top">
    <div class="container">
        <a class="navbar-brand fw-bold fs-3" href="/" style="color:var(--gold);">TK Worldwide Clothing</a>
        <div class="collapse navbar-collapse">
            <ul class="navbar-nav me-auto">
                <li class="nav-item"><a class="nav-link" href="/">Home</a></li>
                <li class="nav-item"><a class="nav-link" href="/women">👗 Women</a></li>
                <li class="nav-item"><a class="nav-link" href="/men">👔 Men</a></li>
                <li class="nav-item"><a class="nav-link" href="/materials">🧵 Materials</a></li>
                <li class="nav-item"><a class="nav-link" href="/kids">🧸 Kids</a></li>
                <li class="nav-item"><a class="nav-link" href="/wishlist">❤️ Wishlist</a></li>
                <li class="nav-item"><a class="nav-link" href="/cart">🛒 Cart</a></li>
            </ul>
            <form class="d-flex me-3" action="/search">
                <input class="form-control me-2 bg-dark text-light" name="q" placeholder="Search global styles...">
                <button class="btn btn-gold" type="submit">🔍</button>
            </form>
            {% if user %}
            <div class="dropdown">
                <button class="btn btn-outline-light dropdown-toggle" data-bs-toggle="dropdown">
                    {{ user['username'] }} {% if user['is_admin'] %}<span class="badge bg-warning">ADMIN</span>{% endif %}
                </button>
                <ul class="dropdown-menu bg-dark text-light">
                    <li><a class="dropdown-item" href="/profile">Profile</a></li>
                    <li><a class="dropdown-item" href="/orders">My Orders</a></li>
                    {% if user['is_admin'] %}<li><a class="dropdown-item text-warning" href="/admin">🔧 Admin Panel</a></li>{% endif %}
                    <li><a class="dropdown-item" href="/logout">Logout</a></li>
                </ul>
            </div>
            {% else %}
            <a href="/login" class="btn btn-outline-light me-2">Login</a>
            <a href="/register" class="btn btn-gold">Register</a>
            {% endif %}
        </div>
    </div>
</nav>

<div class="container mt-5 pt-5">
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for cat, msg in messages %}
            <div class="alert alert-{{ 'success' if cat=='success' else 'danger' }} alert-dismissible">{{ msg }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    {% if page in ['home', 'search', 'category'] %}
    <div class="hero text-center rounded-4 mb-5">
        <div class="container">
            <h1 class="display-4 fw-bold">TK Worldwide Clothing</h1>
            <p class="lead" style="color:var(--teal);">Global Style • Timeless Fashion</p>
        </div>
    </div>
    <div class="row g-4">
        {% for p in products %}
        <div class="col-md-6 col-lg-4 col-xl-3">
            <div class="product-card card h-100 border-0 rounded-4 overflow-hidden">
                <img src="{{ p['image_url'] }}" class="card-img-top" style="height:320px;object-fit:cover;">
                <div class="card-body d-flex flex-column">
                    <h5 class="fw-bold">{{ p['name'] }}</h5>
                    <p class="text-muted small">{{ p['designer'] }}</p>
                    <p class="fs-5 fw-bold mb-3" style="color:var(--gold);">₦{{ p['price']|int:, }}</p>
                    <div class="mt-auto d-flex gap-2">
                        <form action="/add_to_cart/{{ p['id'] }}" method="post">
                            <button class="btn btn-gold flex-fill btn-sm">🛒 Add to Cart</button>
                        </form>
                        <a href="/add_to_wishlist/{{ p['id'] }}" class="btn btn-outline-danger btn-sm">❤️</a>
                    </div>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
    {% endif %}

    {% if page == 'cart' %}
    <h2>Your Cart</h2>
    <table class="table text-light">
        <thead><tr><th>Item</th><th>Qty</th><th>Price</th><th>Subtotal</th></tr></thead>
        <tbody>
        {% for item in cart_items %}
        <tr>
            <td>{{ item['name'] }}</td>
            <td>{{ item['quantity'] }}</td>
            <td>₦{{ item['price']|int:, }}</td>
            <td>₦{{ (item['price']*item['quantity'])|int:, }}</td>
        </tr>
        {% endfor %}
        </tbody>
    </table>
    <h4>Total: ₦{{ total|int:, }}</h4>
    <form action="/paystack/checkout" method="post">
        <textarea name="address" class="form-control mb-3" rows="3" required>12 Victoria Island, Lagos</textarea>
        <button type="submit" class="btn btn-success btn-lg w-100">Pay with Paystack</button>
    </form>
    {% endif %}

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

if __name__ == '__main__':
    print("🚀 TK Worldwide Clothing is running locally!")
    print("Admin → Username: atilola | Password: admin123")
    app.run(debug=True)