import os
from modules.database_connection import create_connection


def retrieve_videos():

    connection = create_connection()

    if connection:

        cursor = None

        try:
            cursor = connection.cursor()

            query = """
            SELECT media_id, media_name, media_data
            FROM media
            WHERE media_type = 'Video'
            """

            cursor.execute(query)

            videos = cursor.fetchall()

            output_folder = (
                r"C:\AI\AI_Multimedia_Intelligence"
                r"\dataset\retrieved_videos"
            )

            os.makedirs(output_folder, exist_ok=True)

            if not videos:
                print("No videos found in database!")
                return

            for video in videos:

                media_id = video[0]
                video_name = video[1]
                binary_data = video[2]

                output_path = os.path.join(
                    output_folder,
                    f"retrieved_{media_id}_{video_name}"
                )

                with open(output_path, "wb") as file:
                    file.write(binary_data)

                print("\nVideo retrieved successfully!")
                print("Database ID:", media_id)
                print("Video Name:", video_name)
                print("Saved Location:", output_path)

            print("\nTotal Videos Retrieved:", len(videos))

        except Exception as error:
            print("Retrieval Error:", error)

        finally:
            if cursor:
                cursor.close()

            connection.close()


if __name__ == "__main__":
    retrieve_videos()