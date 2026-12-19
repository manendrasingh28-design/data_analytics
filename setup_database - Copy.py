import sys
import mysql.connector

# Safety Check: DROP TABLE se pehle user confirmation lein
confirm = input("⚠️ Warning: Ye purana data delete kar dega. Continue? (yes/no): ")
if confirm.strip().lower() != "yes":
    print("Cancelled. Data will be safe, otherwise data will be removed if you type 'yes'.")
    sys.exit()

# 1. Connect to MySQL Server
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root@123"
)
cursor = conn.cursor()

# 2. Database Creation
cursor.execute("CREATE DATABASE IF NOT EXISTS ecommerce_live_db;")
cursor.execute("USE ecommerce_live_db;")

# Foreign key checks temporarily off taaki drop clean ho
cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
for table in ["order_items", "orders", "inventory", "products", "customers"]:
    cursor.execute(f"DROP TABLE IF EXISTS {table};")
cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

# 3. Create 5 Tables
tables_sql = [
    """
    CREATE TABLE customers (
        customer_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(100),
        city VARCHAR(50),
        state VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE products (
        product_id INT AUTO_INCREMENT PRIMARY KEY,
        product_name VARCHAR(150) NOT NULL,
        category VARCHAR(50),
        price DECIMAL(10, 2) NOT NULL,
        cost_price DECIMAL(10, 2) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE inventory (
        inventory_id INT AUTO_INCREMENT PRIMARY KEY,
        product_id INT UNIQUE,
        stock_quantity INT DEFAULT 100,
        warehouse_location VARCHAR(50),
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE orders (
        order_id INT AUTO_INCREMENT PRIMARY KEY,
        customer_id INT,
        order_status VARCHAR(20) DEFAULT 'Delivered',
        payment_method VARCHAR(20),
        total_amount DECIMAL(10, 2),
        order_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );
    """,
    """
    CREATE TABLE order_items (
        order_item_id INT AUTO_INCREMENT PRIMARY KEY,
        order_id INT,
        product_id INT,
        quantity INT,
        unit_price DECIMAL(10, 2),
        FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    """
]

for query in tables_sql:
    cursor.execute(query)

# 4. Insert Seed Products
products_data = [
    ("Smartphone Pro 5G", "Electronics", 24999.00, 18500.00),
    ("True Wireless Earbuds", "Electronics", 1999.00, 950.00),
    ("Fitness Smartwatch", "Electronics", 3499.00, 1900.00),
    ("Slim Fit Casual Shirt", "Fashion", 1299.00, 520.00),
    ("Stretch Denim Jeans", "Fashion", 2199.00, 900.00),
    ("Breathable Running Shoes", "Footwear", 2999.00, 1350.00),
    ("Drip Coffee Maker", "Home & Kitchen", 3999.00, 2300.00),
    ("Stainless Steel Kettle", "Home & Kitchen", 1199.00, 580.00),
    ("Whey Protein 1kg", "Fitness", 2799.00, 1600.00),
    ("Eco Rubber Yoga Mat", "Fitness", 799.00, 310.00)
]
cursor.executemany(
    "INSERT INTO products (product_name, category, price, cost_price) VALUES (%s, %s, %s, %s)",
    products_data
)

# 5. Insert Initial Inventory (100 units each)
cursor.execute("SELECT product_id FROM products;")
p_ids = cursor.fetchall()
inventory_data = [(pid[0], 100, "Indore Hub") for pid in p_ids]
cursor.executemany(
    "INSERT INTO inventory (product_id, stock_quantity, warehouse_location) VALUES (%s, %s, %s)",
    inventory_data
)

# 6. Insert Seed Customers
customers_data = [
    ("Aman Verma", "aman@example.com", "Indore", "Madhya Pradesh"),
    ("Sneha Sharma", "sneha@example.com", "Bhopal", "Madhya Pradesh"),
    ("Rohan Mehta", "rohan@example.com", "Mumbai", "Maharashtra"),
    ("Pooja Nair", "pooja@example.com", "Pune", "Maharashtra"),
    ("Vikas Gupta", "vikas@example.com", "Delhi", "Delhi"),
    ("Neha Rao", "neha@example.com", "Bengaluru", "Karnataka"),
    ("Rahul Jain", "rahul@example.com", "Ahmedabad", "Gujarat"),
    ("Anjali Singh", "anjali@example.com", "Jaipur", "Rajasthan"),
    ("Karan Malhotra", "karan@example.com", "Chandigarh", "Punjab"),
    ("Divya Patel", "divya@example.com", "Surat", "Gujarat")
]
cursor.executemany(
    "INSERT INTO customers (name, email, city, state) VALUES (%s, %s, %s, %s)",
    customers_data
)

# 7. Create DirectQuery Reporting View
cursor.execute("""
CREATE OR REPLACE VIEW vw_powerbi_live_sales AS
SELECT 
    o.order_id,
    o.order_timestamp,
    c.name AS customer_name,
    c.city,
    c.state,
    p.product_id,
    p.product_name,
    p.category,
    oi.quantity,
    oi.unit_price,
    o.total_amount,
    (oi.quantity * (oi.unit_price - p.cost_price)) AS net_profit,
    o.order_status,
    o.payment_method,
    i.stock_quantity AS current_stock
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN inventory i ON p.product_id = i.product_id;
""")

conn.commit()
cursor.close()
conn.close()
print("Success: ecommerce_live_db ready with 5 tables, seeds, and Power BI View!")