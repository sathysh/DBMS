# db_connection.py
import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="sathysh14",  # change this
        database="new_retail_db"   # change this
    )
