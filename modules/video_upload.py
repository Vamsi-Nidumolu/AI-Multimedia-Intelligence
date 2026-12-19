import os
from modules.database_connection import create_connection


def upload_video(file_path):

    if not os.path.exists(file_path):
        print("Video file not found!")
        return

    video_name = os.path.basename(file_path)

    with open(file_path, "rb") as file:
        binary_data = file.read()

    connection = create_connection()

    if connection:

        cursor = None

        try:
            cursor = connection.cursor()

            query = """
            INSERT INTO media
            (media_name, media_type, media_data, mime_type, file_size)
            VALUES (%s, %s, %s, %s, %s)
            """

            values = (
                video_name,
                "Video",
                binary_data,
                "video/mp4",
                len(binary_data)
            )

            cursor.execute(query, values)
            connection.commit()

            print("\nVideo uploaded successfully!")
            print("Video Name:", video_name)
            print("Video Size:", len(binary_data), "bytes")
            print("Database ID:", cursor.lastrowid)

        except Exception as error:
            connection.rollback()
            print("Upload Error:", error)

        finally:
            if cursor:
                cursor.close()

            connection.close()


if __name__ == "__main__":

    video_path = (
        r"C:\AI\AI_Multimedia_Intelligence"
        r"\dataset\videos\sample.mp4"
    )

    upload_video(video_path)