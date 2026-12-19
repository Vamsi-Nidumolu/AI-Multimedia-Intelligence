from modules.database_connection import create_connection


def register_person(person_name, description=""):

    if not person_name or not person_name.strip():
        return False, "Please enter a person name."

    connection = create_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO persons (person_name, description)
            VALUES (%s, %s)
            """,
            (person_name.strip(), description.strip())
        )

        connection.commit()

        person_id = cursor.lastrowid

        return True, person_id

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()