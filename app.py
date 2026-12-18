from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)

# Change this secret key before deploying the website publicly.
app.config["SECRET_KEY"] = "shopease-change-this-secret-key"

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "shopease.db"


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# ---------------- CREATE DATABASE TABLES ----------------

def initialize_database():
    with get_db() as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL,
                image TEXT,
                featured INTEGER DEFAULT 0
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                items TEXT NOT NULL,
                total REAL NOT NULL,
                order_date TEXT NOT NULL
            )
        """)

        product_count = db.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if product_count == 0:
            sample_products = [
                (
                    "Classic Everyday Shirt",
                    "Clothing",
                    "A comfortable shirt for everyday use.",
                    899,
                    "https://images.unsplash.com/photo-1596755389378-c31d21fd1273?w=900",
                    1
                ),
                (
                    "Minimal Sneakers",
                    "Clothing",
                    "Simple and comfortable everyday sneakers.",
                    1499,
                    "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=900",
                    1
                ),
                (
                    "Wireless Headphones",
                    "Electronics",
                    "Wireless headphones for music and calls.",
                    2299,
                    "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=900",
                    1
                ),
                (
                    "Classic Wrist Watch",
                    "Accessories",
                    "A simple watch for everyday styling.",
                    1799,
                    "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=900",
                    1
                ),
                (
                    "Decorative Table Lamp",
                    "Home & Living",
                    "A stylish lamp for your room or workspace.",
                    1199,
                    "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?w=900",
                    0
                ),
                (
                    "Travel Backpack",
                    "Accessories",
                    "A practical backpack for everyday travel.",
                    999,
                    "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=900",
                    0
                )
            ]

            db.executemany("""
                INSERT INTO products
                (name, category, description, price, image, featured)
                VALUES (?, ?, ?, ?, ?, ?)
            """, sample_products)


# ---------------- HELPER FUNCTIONS ----------------

def get_cart():
    """Return the shopping cart stored in the session."""
    return session.get("cart", {})


def get_cart_products():
    """Get product details for all items in the cart."""
    cart = get_cart()
    cart_products = []
    total = 0

    if not cart:
        return cart_products, total

    with get_db() as db:
        for product_id, quantity in cart.items():
            product = db.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if product:
                quantity = int(quantity)
                subtotal = product["price"] * quantity

                cart_products.append({
                    "product": product,
                    "quantity": quantity,
                    "subtotal": subtotal
                })

                total += subtotal

    return cart_products, total


def cart_count():
    """Return the total number of items in the cart."""
    return sum(int(quantity) for quantity in get_cart().values())


@app.context_processor
def inject_cart_count():
    return {"cart_count": cart_count()}


# ---------------- HOME PAGE ----------------

@app.route("/")
def home():
    with get_db() as db:
        featured_products = db.execute("""
            SELECT * FROM products
            WHERE featured = 1
            ORDER BY id DESC
        """).fetchall()

        categories = db.execute("""
            SELECT DISTINCT category FROM products
            ORDER BY category
        """).fetchall()

    return render_template(
        "index.html",
        products=featured_products,
        categories=categories
    )


# ---------------- SHOP PAGE ----------------

@app.route("/shop")
def shop():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    query = "SELECT * FROM products WHERE 1=1"
    parameters = []

    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        parameters.extend([f"%{search}%", f"%{search}%"])

    if category:
        query += " AND category = ?"
        parameters.append(category)

    query += " ORDER BY id DESC"

    with get_db() as db:
        products = db.execute(query, parameters).fetchall()
        categories = db.execute("""
            SELECT DISTINCT category FROM products
            ORDER BY category
        """).fetchall()

    return render_template(
        "shop.html",
        products=products,
        categories=categories,
        selected_category=category,
        search=search
    )


# ---------------- PRODUCT DETAILS ----------------

@app.route("/product/<int:product_id>")
def product(product_id):
    with get_db() as db:
        selected_product = db.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()

    if selected_product is None:
        flash("Product not found.", "error")
        return redirect(url_for("shop"))

    return render_template(
        "product.html",
        product=selected_product
    )


# ---------------- ADD TO CART ----------------

@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    with get_db() as db:
        product = db.execute(
            "SELECT id FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()

    if product is None:
        flash("This product is not available.", "error")
        return redirect(url_for("shop"))

    cart = get_cart()
    product_key = str(product_id)

    cart[product_key] = int(cart.get(product_key, 0)) + 1
    session["cart"] = cart

    flash("Product added to your cart!", "success")
    return redirect(request.referrer or url_for("shop"))


# ---------------- CART PAGE ----------------

@app.route("/cart")
def cart():
    products, total = get_cart_products()

    return render_template(
        "cart.html",
        cart_products=products,
        total=total
    )


# ---------------- UPDATE CART ----------------

@app.route("/update-cart/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    quantity = request.form.get("quantity", type=int)

    cart = get_cart()
    product_key = str(product_id)

    if quantity is None or quantity < 1:
        cart.pop(product_key, None)
    elif product_key in cart:
        cart[product_key] = min(quantity, 99)

    session["cart"] = cart

    flash("Your cart has been updated.", "success")
    return redirect(url_for("cart"))


# ---------------- REMOVE FROM CART ----------------

@app.route("/remove-from-cart/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)

    session["cart"] = cart

    flash("Product removed from your cart.", "success")
    return redirect(url_for("cart"))


# ---------------- CHECKOUT PAGE ----------------

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_products, total = get_cart_products()

    if not cart_products:
        flash("Your cart is empty.", "error")
        return redirect(url_for("shop"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not all([name, email, phone, address]):
            flash("Please complete all the fields.", "error")
            return render_template(
                "checkout.html",
                cart_products=cart_products,
                total=total
            )

        order_items = []

        for item in cart_products:
            order_items.append(
                f'{item["product"]["name"]} x {item["quantity"]}'
            )

        items_text = ", ".join(order_items)
        order_date = datetime.now().strftime("%d-%m-%Y %H:%M")

        with get_db() as db:
            cursor = db.execute("""
                INSERT INTO orders
                (customer_name, email, phone, address,
                 items, total, order_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                name,
                email,
                phone,
                address,
                items_text,
                total,
                order_date
            ))

            order_id = cursor.lastrowid

        session["cart"] = {}

        return render_template(
            "success.html",
            order_id=order_id,
            customer_name=name
        )

    return render_template(
        "checkout.html",
        cart_products=cart_products,
        total=total
    )


# ---------------- ADMIN DASHBOARD ----------------
# Demo only: this route is NOT password-protected.
# Do not deploy it publicly until proper admin authentication is added.

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", type=float)
        image = request.form.get("image", "").strip()
        featured = 1 if request.form.get("featured") == "yes" else 0

        if not name or not category or not description or price is None or price <= 0:
            flash("Please enter valid product details.", "error")
            return redirect(url_for("admin"))

        with get_db() as db:
            db.execute("""
                INSERT INTO products
                (name, category, description, price, image, featured)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, category, description, price, image, featured))

        flash("Product added successfully.", "success")
        return redirect(url_for("admin"))

    with get_db() as db:
        products = db.execute(
            "SELECT * FROM products ORDER BY id DESC"
        ).fetchall()

        orders = db.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    return render_template(
        "admin.html",
        products=products,
        orders=orders
    )


# ---------------- DELETE PRODUCT ----------------

@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    with get_db() as db:
        db.execute(
            "DELETE FROM products WHERE id = ?",
            (product_id,)
        )

    flash("Product deleted.", "success")
    return redirect(url_for("admin"))


# ---------------- ABOUT PAGE ----------------

@app.route("/about")
def about():
    return render_template("about.html")


# ---------------- CONTACT PAGE ----------------

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        if name and email and message:
            flash("Thank you for contacting ShopEase!", "success")
            return redirect(url_for("contact"))

        flash("Please complete all fields.", "error")

    return render_template("contact.html")


# ---------------- START APPLICATION ----------------


# ---------------- START APPLICATION ----------------

# Initialize database whenever the app starts,
# including when deployed using Gunicorn.
initialize_database()

if __name__ == "__main__":
    app.run(debug=True)
