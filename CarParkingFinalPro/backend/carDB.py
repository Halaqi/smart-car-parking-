import pymysql
import datetime
from config import DB_CONFIG


def get_connection():
    """Create a new DB connection"""
    return pymysql.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        cursorclass=pymysql.cursors.DictCursor
    )


def save_car(id_no, full_name, plate_number):
    """Insert one car into DB"""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = """
                INSERT INTO registered_cars (id_no, full_name, plate_number)
                VALUES (%s, %s, %s)
            """
            cursor.execute(sql, (id_no, full_name, plate_number))
        connection.commit()
    finally:
        connection.close()


def get_all_cars():
    """Fetch all cars"""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = """
                SELECT id, id_no, full_name, plate_number, created_at
                FROM registered_cars
                ORDER BY id DESC
            """
            cursor.execute(sql)
            rows = cursor.fetchall()
            return rows
    finally:
        connection.close()


def get_car_by_idno(id_no):
    """Fetch one car by ID No"""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = "SELECT * FROM registered_cars WHERE id_no = %s"
            cursor.execute(sql, (id_no,))
            return cursor.fetchone()
    finally:
        connection.close()


def update_car(id_no, full_name, plate_number):
    """Update car info by ID No"""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = """
                UPDATE registered_cars
                SET full_name = %s, plate_number = %s
                WHERE id_no = %s
            """
            cursor.execute(sql, (full_name, plate_number, id_no))
        connection.commit()
    finally:
        connection.close()


def delete_car(id_no):
    """Delete car by ID No"""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = "DELETE FROM registered_cars WHERE id_no = %s"
            cursor.execute(sql, (id_no,))
        connection.commit()
    finally:
        connection.close()


# ---- Get car by plate ----
def get_car_by_plate(plate_number):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            sql = "SELECT * FROM registered_cars WHERE plate_number = %s"
            cursor.execute(sql, (plate_number,))
            return cursor.fetchone()
    finally:
         connection.close()
# ---- Save entering car ----
def save_entering_car(full_name, plate_number):
    conn = get_connection()
    cursor = conn.cursor()
    query = "INSERT INTO entering_cars (full_name, plate_number, entry_time) VALUES (%s, %s, %s)"
    cursor.execute(query, (full_name, plate_number, datetime.now()))
    conn.commit()
    conn.close()