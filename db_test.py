
import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        port="5433",
        database="zippto_night_owl",
        user="postgres",
        password="saksham@73"
    )

    print("PostgreSQL Connected Successfully!")

    cursor = conn.cursor()
    cursor.execute("SELECT current_database();")

    print("Database:", cursor.fetchone()[0])

    cursor.close()
    conn.close()

except Exception as e:
    print("Connection Error:", e)
