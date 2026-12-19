import time
import random
import mysql.connector

def run_live_stream():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root@123",
        database="ecommerce_live_db"
    )
    cursor = conn.cursor()

    statuses = ['Delivered', 'Delivered', 'Delivered', 'Placed', 'Cancelled']
    payment_methods = ['UPI', 'Credit Card', 'COD', 'NetBanking']

    print("==================================================")
    print("LIVE STREAMER ACTIVE: Inserting orders every 3-5s")
    print("Press Ctrl + C to stop.")
    print("==================================================")

    while True:
        try:
            # Random Customer choose karein
            cursor.execute("SELECT customer_id FROM customers ORDER BY RAND() LIMIT 1;")
            cust_id = cursor.fetchone()[0]

            # Random Product & Price choose karein
            cursor.execute("SELECT product_id, price FROM products ORDER BY RAND() LIMIT 1;")
            prod_id, unit_price = cursor.fetchone()

            quantity = random.randint(1, 3)
            total_amt = float(unit_price) * quantity
            status = random.choice(statuses)
            pay_method = random.choice(payment_methods)

            # 1. Orders table insert
            cursor.execute(
                """
                INSERT INTO orders (customer_id, order_status, payment_method, total_amount) 
                VALUES (%s, %s, %s, %s)
                """,
                (cust_id, status, pay_method, total_amt)
            )
            order_id = cursor.lastrowid

            # 2. Order items insert
            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price) 
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, prod_id, quantity, unit_price)
            )

            # 3. Stock Update (Agar Cancelled na ho)
            if status != 'Cancelled':
                cursor.execute(
                    """
                    UPDATE inventory 
                    SET stock_quantity = GREATEST(stock_quantity - %s, 0) 
                    WHERE product_id = %s
                    """,
                    (quantity, prod_id)
                )

            conn.commit()
            print(f"[LIVE] Order #{order_id:<5} | Product: {prod_id} | Status: {status:<10} | Mode: {pay_method:<12} | ₹{total_amt:.2f}")

            time.sleep(random.uniform(3.0, 5.5))

        except mysql.connector.Error as err:
            print("DB Error:", err)
            time.sleep(3)
        except KeyboardInterrupt:
            print("\nStream stopped by user.")
            break

    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_live_stream()


import time
import random
import mysql.connector
from faker import Faker

fake_in = Faker('en_IN')  # Indian names, cities, states ke liye
fake_en = Faker()         # Clean product names ke liye

CATEGORY_CONFIG = {
    "Electronics": (999, 45000),
    "Fashion": (499, 4999),
    "Footwear": (799, 6999),
    "Home & Kitchen": (599, 12999),
    "Fitness": (499, 8999),
    "Beauty & Personal Care": (299, 3499),
    "Books & Stationery": (199, 1999)
}

def add_dynamic_customer(cursor):
    full_name = fake_in.name()
    email = f"{fake_en.user_name()}{random.randint(100, 99999)}@example.com"
    city = fake_in.city()
    state = fake_in.state()

    cursor.execute(
        "INSERT INTO customers (name, email, city, state) VALUES (%s, %s, %s, %s)",
        (full_name, email, city, state)
    )
    cust_id = cursor.lastrowid
    print(f"[NEW CUSTOMER] #{cust_id:<4} | {full_name} | {city}, {state}")

def add_dynamic_product(cursor):
    category = random.choice(list(CATEGORY_CONFIG.keys()))
    min_p, max_p = CATEGORY_CONFIG[category]

    brand = fake_en.company().split()[0].replace(",", "")
    descriptor = fake_en.word().capitalize()
    model_code = random.choice(["Pro", "Max", "Plus", "Lite", "X", "2026", f"{random.randint(100, 999)}"])
    product_name = f"{brand} {descriptor} {model_code}"

    base_price = random.randint(min_p // 100, max_p // 100) * 100 - 1
    price = float(max(base_price, 199))
    cost_price = round(price * random.uniform(0.50, 0.75), 2)

    cursor.execute(
        "INSERT INTO products (product_name, category, price, cost_price) VALUES (%s, %s, %s, %s)",
        (product_name, category, price, cost_price)
    )
    prod_id = cursor.lastrowid
    initial_stock = random.randint(30, 150)
    warehouse = random.choice(["Indore Hub", "Mumbai Central", "Delhi NCR Hub", "Bengaluru South"])

    cursor.execute(
        "INSERT INTO inventory (product_id, stock_quantity, warehouse_location) VALUES (%s, %s, %s)",
        (prod_id, initial_stock, warehouse)
    )
    print(f"[NEW PRODUCT]  #{prod_id:<4} | {product_name} ({category}) | ₹{price} | Stock: {initial_stock}")

def restock_low_inventory(cursor):
    cursor.execute("SELECT product_id, stock_quantity FROM inventory WHERE stock_quantity < 15;")
    for prod_id, current_qty in cursor.fetchall():
        added_qty = random.randint(40, 100)
        cursor.execute(
            "UPDATE inventory SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
            (added_qty, prod_id)
        )
        print(f"[RESTOCK]      Product #{prod_id} | Old: {current_qty} -> Added: +{added_qty}")

def run_live_stream():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root@123",
        database="ecommerce_live_db"
    )
    cursor = conn.cursor()

    statuses = ['Delivered', 'Delivered', 'Delivered', 'Placed', 'Cancelled']
    payment_methods = ['UPI', 'Credit Card', 'COD', 'NetBanking']

    print("==================================================================")
    print("100% DYNAMIC LIVE STREAMER ACTIVE | Press Ctrl + C to stop.")
    print("==================================================================")

    cycle = 0
    while True:
        try:
            cycle += 1

            if random.random() < 0.35:
                add_dynamic_customer(cursor)

            if random.random() < 0.20:
                add_dynamic_product(cursor)

            if cycle % 5 == 0:
                restock_low_inventory(cursor)

            cursor.execute("SELECT customer_id FROM customers ORDER BY RAND() LIMIT 1;")
            cust_row = cursor.fetchone()

            # Sirf wahi product select karein jiska stock available ho
            cursor.execute("""
                SELECT p.product_id, p.price 
                FROM products p
                JOIN inventory i ON p.product_id = i.product_id
                WHERE i.stock_quantity > 0
                ORDER BY RAND() LIMIT 1;
            """)
            prod_row = cursor.fetchone()

            if not cust_row or not prod_row:
                restock_low_inventory(cursor)
                conn.commit()
                continue

            cust_id = cust_row[0]
            prod_id, unit_price = prod_row

            quantity = random.randint(1, 4)
            total_amt = float(unit_price) * quantity
            status = random.choice(statuses)
            pay_method = random.choice(payment_methods)

            cursor.execute(
                """
                INSERT INTO orders (customer_id, order_status, payment_method, total_amount) 
                VALUES (%s, %s, %s, %s)
                """,
                (cust_id, status, pay_method, total_amt)
            )
            order_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price) 
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, prod_id, quantity, unit_price)
            )

            if status != 'Cancelled':
                cursor.execute(
                    """
                    UPDATE inventory 
                    SET stock_quantity = GREATEST(stock_quantity - %s, 0) 
                    WHERE product_id = %s
                    """,
                    (quantity, prod_id)
                )

            conn.commit()
            print(f"[ORDER]        #{order_id:<5} | Cust: {cust_id:<4} | Prod: {prod_id:<3} | Qty: {quantity} | {status:<9} | ₹{total_amt:.2f}")

            time.sleep(random.uniform(2.0, 4.0))

        except mysql.connector.Error as err:
            conn.rollback()
            print("DB Error:", err)
            time.sleep(3)
        except KeyboardInterrupt:
            print("\nStream stopped by user.")
            break

    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_live_stream()
    
    