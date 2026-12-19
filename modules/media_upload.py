import os
from modules.database_connection import create_connection


def upload_media(file_path):

    if not os.path.exists(file_path):
        print("File does not exist!")
        return

    file_name = os.path.basename(file_path)
    extension = os.path.splitext(file_name)[1].lower()

    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".mp4": "video/mp4",
        ".avi": "video/x-msvideo",
        ".mov": "video/quicktime"
    }

    if extension not in mime_types:
        print("Unsupported file format!")
        return

    media_type = (
        "Image" if extension in [".jpg", ".jpeg", ".png"]
        else "Video"
    )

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
                file_name,
                media_type,
                binary_data,
                mime_types[extension],
                len(binary_data)
            )

            cursor.execute(query, values)
            connection.commit()

            print("Media uploaded successfully!")
            print("Name:", file_name)
            print("Type:", media_type)
            print("Size:", len(binary_data), "bytes")
            print("Database ID:", cursor.lastrowid)

        except Exception as error:
            connection.rollback()
            print("Upload Error:", error)

        finally:
            if cursor:
                cursor.close()
            connection.close()


if __name__ == "__main__":

    image_folder = r"C:\AI\AI_Multimedia_Intelligence\dataset\images"

    image_names = [
        "sample.jpg",
        "sample2.jpg",
        "sample3.jpg"
    ]

    for image_name in image_names:

        image_path = os.path.join(image_folder, image_name)

        print("\nUploading:", image_name)

        upload_media(image_path)