import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="sathysh14",     # update this
    database="orders"      # update this
)

print("✅ Connected!")
conn.close()
