import sqlite3
import os

def create_test_database():
    db_path = os.path.join(os.path.dirname(__file__), 'test_database.db')
    
    if os.path.exists(db_path):
        os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            category TEXT,
            description TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    users = [
        ('张三', 'zhangsan@example.com'),
        ('李四', 'lisi@example.com'),
        ('王五', 'wangwu@example.com'),
        ('赵六', 'zhaoliu@example.com'),
        ('钱七', 'qianqi@example.com'),
    ]
    cursor.executemany('INSERT INTO users (username, email) VALUES (?, ?)', users)
    
    products = [
        ('笔记本电脑', 5999.99, 100, '电子产品', '高性能笔记本电脑'),
        ('无线鼠标', 99.99, 500, '配件', '人体工学无线鼠标'),
        ('机械键盘', 399.00, 200, '配件', '青轴机械键盘'),
        ('显示器', 1299.00, 50, '电子产品', '27英寸4K显示器'),
        ('USB-C扩展坞', 199.00, 150, '配件', '多接口USB-C扩展坞'),
    ]
    cursor.executemany('''
        INSERT INTO products (name, price, stock, category, description) 
        VALUES (?, ?, ?, ?, ?)
    ''', products)
    
    orders = [
        (1, 1, 1, 5999.99),
        (1, 2, 2, 199.98),
        (2, 3, 1, 399.00),
        (3, 4, 1, 1299.00),
        (3, 5, 1, 199.00),
        (4, 1, 2, 11999.98),
        (5, 2, 1, 99.99),
        (5, 3, 1, 399.00),
    ]
    cursor.executemany('''
        INSERT INTO orders (user_id, product_id, quantity, total_price) 
        VALUES (?, ?, ?, ?)
    ''', orders)
    
    cursor.execute('''
        CREATE TABLE "order details" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            "special note" TEXT,
            "price with tax" REAL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE "table""with""quotes" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            value TEXT
        )
    ''')
    
    cursor.execute('''
        INSERT INTO "order details" (order_id, "special note", "price with tax")
        VALUES (1, '加急配送', 105.00), (2, '易碎品', 200.50)
    ''')
    
    cursor.execute('''
        INSERT INTO "table""with""quotes" (value)
        VALUES ('测试1'), ('测试2')
    ''')
    
    conn.commit()
    conn.close()
    
    print(f"测试数据库已创建: {db_path}")
    print("包含的表: users, products, orders")
    print("\n表结构:")
    print("  - users: id, username, email, created_at, is_active")
    print("  - products: id, name, price, stock, category, description")
    print("  - orders: id, user_id, product_id, quantity, total_price, order_date")
    print("  - order details: 含空格的表名测试")
    print("  - table\"with\"quotes: 含双引号的表名测试")


if __name__ == "__main__":
    create_test_database()
