from io import BytesIO
from PIL import Image
from modules.database_connection import create_connection


def preview_image(media_id):

    connection = create_connection()

    if connection:

        cursor = None

        try:
            cursor = connection.cursor()

            query = """
            SELECT media_name, media_data
            FROM media
            WHERE media_id = %s
            AND media_type = 'Image'
            """

            cursor.execute(query, (media_id,))

            result = cursor.fetchone()

            if result:

                image_name = result[0]
                binary_data = result[1]

                image = Image.open(BytesIO(binary_data))

                print("Image Name:", image_name)
                print("Image Format:", image.format)
                print("Image Dimensions:", image.size)

                image.show()

            else:
                print("Image not found!")

        except Exception as error:
            print("Preview Error:", error)

        finally:
            if cursor:
                cursor.close()

            connection.close()


if __name__ == "__main__":

    preview_image(1)