
from app import get_db

conn = get_db()
cursor = conn.cursor()

with open("schema.sql", "r", encoding="utf-8") as file:
    sql_script = file.read()

try:
    for statement in sql_script.split(";"):
        statement = statement.strip()
        if statement:
            cursor.execute(statement)

    conn.commit()
    print("CLOUD DATABASE CREATED SUCCESSFULLY!")
    print("Tables: categories, books, members, loans")

except Exception as e:
    conn.rollback()
    print("Database setup failed:", e)

finally:
    cursor.close()
    conn.close()
