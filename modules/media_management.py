import mimetypes

from modules.database_connection import create_connection


# 1. ADD NEW IMAGE OR VIDEO
def add_media(uploaded_file, username="admin"):

    connection = create_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:

        media_name = uploaded_file.name

        file_data = uploaded_file.getvalue()

        file_size = len(file_data)

        mime_type = (
            uploaded_file.type
            or mimetypes.guess_type(media_name)[0]
            or "application/octet-stream"
        )

        if mime_type.startswith("image/"):
            media_type = "Image"

        elif mime_type.startswith("video/"):
            media_type = "Video"

        else:
            return False, "Only image and video files are supported."

        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE username = %s
            LIMIT 1
            """,
            (username,)
        )

        user = cursor.fetchone()

        if user is None:
            return False, "Uploader account not found in database."

        uploaded_by = user[0]

        cursor.execute(
            """
            INSERT INTO media
            (media_name, media_type, media_data,
             mime_type, file_size, uploaded_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                media_name,
                media_type,
                file_data,
                mime_type,
                file_size,
                uploaded_by
            )
        )

        connection.commit()

        return True, "Media uploaded successfully!"

    except Exception as error:

        connection.rollback()

        return False, str(error)

    finally:

        cursor.close()
        connection.close()


# 2. VIEW ALL STORED MEDIA
def get_all_media():

    connection = create_connection()

    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                media_id,
                media_name,
                media_type,
                mime_type,
                file_size,
                upload_date
            FROM media
            ORDER BY media_id DESC
            """
        )

        records = cursor.fetchall()

        return records

    finally:

        cursor.close()
        connection.close()


# 3. UPDATE MEDIA NAME
def update_media_name(media_id, new_name):

    connection = create_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            UPDATE media
            SET media_name = %s
            WHERE media_id = %s
            """,
            (new_name, media_id)
        )

        connection.commit()

        if cursor.rowcount == 0:
            return False, "Media not found."

        return True, "Media name updated successfully!"

    except Exception as error:

        connection.rollback()

        return False, str(error)

    finally:

        cursor.close()
        connection.close()


# 4. DELETE MEDIA
def delete_media(media_id):

    connection = create_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            DELETE FROM media
            WHERE media_id = %s
            """,
            (media_id,)
        )

        connection.commit()

        if cursor.rowcount == 0:
            return False, "Media not found."

        return True, "Media deleted successfully!"

    except Exception as error:

        connection.rollback()

        return False, str(error)

    finally:

        cursor.close()
        connection.close()