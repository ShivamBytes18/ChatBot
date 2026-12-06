from database import init_db

try:
    init_db()
    print("Database tables created successfully!")
except Exception as error:
    print("Database initialization failed:", error)