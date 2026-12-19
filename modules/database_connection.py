import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()


def create_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "multimedia_ai_db"),
            port=int(os.getenv("DB_PORT", "3306"))
        )

        if connection.is_connected():
            print("MySQL Database Connected Successfully!")
            return connection

    except Error as error:
        print("Database Connection Error:", error)
        return None