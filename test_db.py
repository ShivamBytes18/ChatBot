
from sqlalchemy import text
from database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        )

        database, user = result.fetchone()

        print("MySQL connected successfully!")
        print("Database:", database)
        print("User:", user)

except Exception as error:
    print("Connection failed:", error)
