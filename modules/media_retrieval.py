import os
from modules.database_connection import create_connection


def retrieve_images():

    connection = create_connection()

    if connection:

        cursor = None

        try:
            cursor = connection.cursor()

            query = """
            SELECT media_id, media_name, media_data
            FROM media
            WHERE media_type = 'Image'
            """

            cursor.execute(query)

            images = cursor.fetchall()

            output_folder = r"C:\AI\AI_Multimedia_Intelligence\dataset\retrieved_images"

            os.makedirs(output_folder, exist_ok=True)

            if not images:
                print("No images found in the database!")
                return

            for image in images:

                media_id = image[0]
                media_name = image[1]
                binary_data = image[2]

                output_path = os.path.join(
                    output_folder,
                    f"retrieved_{media_id}_{media_name}"
                )

                with open(output_path, "wb") as file:
                    file.write(binary_data)

                print("\nImage retrieved successfully!")
                print("Database ID:", media_id)
                print("Image Name:", media_name)
                print("Saved Location:", output_path)

            print("\nTotal Images Retrieved:", len(images))

        except Exception as error:
            print("Retrieval Error:", error)

        finally:
            if cursor:
                cursor.close()

            connection.close()


if __name__ == "__main__":
    retrieve_images()