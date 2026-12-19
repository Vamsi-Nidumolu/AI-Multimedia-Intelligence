import cv2
import json
import hashlib
import mimetypes
import numpy as np

from pathlib import Path

from modules.person_registration_service import load_face_model
from modules.database_connection import create_connection


# --------------------------------------------------
# DATASET LOCATION
# --------------------------------------------------

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

DATASET_FOLDER = PROJECT_FOLDER / "Personal_Dataset"

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png"
}


# --------------------------------------------------
# BULK DATASET IMPORTER
# --------------------------------------------------

def import_personal_dataset():

    if not DATASET_FOLDER.exists():
        print("Personal_Dataset folder not found!")
        return

    print("\nLoading InsightFace model...")

    face_app = load_face_model()

    print("\nScanning personal dataset...")

    prepared_photos = []

    skipped_photos = []

    # --------------------------------------------------
    # READ EXISTING FOLDERS
    # --------------------------------------------------

    person_folders = [
        folder
        for folder in DATASET_FOLDER.iterdir()
        if folder.is_dir()
    ]

    if not person_folders:
        print("No person folders found!")
        return

    print("People found:", len(person_folders))

    # --------------------------------------------------
    # PROCESS PHOTOGRAPHS
    # --------------------------------------------------

    for person_folder in person_folders:

        person_name = person_folder.name.strip()

        print("\nProcessing person:", person_name)

        image_files = [
            file
            for file in person_folder.rglob("*")
            if file.is_file()
            and file.suffix.lower() in SUPPORTED_EXTENSIONS
        ]

        print("Photographs found:", len(image_files))

        for image_path in image_files:

            try:

                image_bytes = image_path.read_bytes()

                image_array = np.frombuffer(
                    image_bytes,
                    dtype=np.uint8
                )

                image = cv2.imdecode(
                    image_array,
                    cv2.IMREAD_COLOR
                )

                if image is None:
                    skipped_photos.append(
                        (str(image_path), "Invalid image")
                    )
                    continue

                faces = face_app.get(image)

                if len(faces) != 1:

                    skipped_photos.append(
                        (
                            str(image_path),
                            "Expected one face, found "
                            + str(len(faces))
                        )
                    )

                    continue

                embedding = faces[0].normed_embedding

                if embedding is None or len(embedding) != 512:

                    skipped_photos.append(
                        (str(image_path), "Invalid embedding")
                    )

                    continue

                image_hash = hashlib.sha256(
                    image_bytes
                ).hexdigest()

                prepared_photos.append({

                    "person_name": person_name,

                    "media_name": image_path.name,

                    "media_data": image_bytes,

                    "mime_type": (
                        mimetypes.guess_type(image_path.name)[0]
                        or "image/jpeg"
                    ),

                    "embedding": embedding,

                    "confidence": float(faces[0].det_score),

                    "image_hash": image_hash

                })

                print("Processed:", image_path.name)

            except Exception as error:

                skipped_photos.append(
                    (str(image_path), str(error))
                )

    # --------------------------------------------------
    # DATABASE CONNECTION
    # --------------------------------------------------

    connection = create_connection()

    if connection is None:
        print("Database connection failed!")
        return

    cursor = connection.cursor()

    new_people = 0
    imported_photos = 0
    duplicate_photos = 0

    try:

        # Find admin uploader.

        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE username = %s
            LIMIT 1
            """,
            ("admin",)
        )

        user_record = cursor.fetchone()

        if user_record is None:
            raise Exception("Admin user not found!")

        uploaded_by = user_record[0]

        # --------------------------------------------------
        # LOAD EXISTING IMAGE HASHES
        # --------------------------------------------------

        print("\nChecking existing photographs...")

        cursor.execute(
            """
            SELECT media_data
            FROM media
            WHERE media_type = 'Image'
            """
        )

        existing_hashes = set()

        for record in cursor.fetchall():

            existing_hash = hashlib.sha256(
                bytes(record[0])
            ).hexdigest()

            existing_hashes.add(existing_hash)

        # --------------------------------------------------
        # REGISTER PEOPLE AND IMPORT PHOTOS
        # --------------------------------------------------

        person_ids = {}

        for photo in prepared_photos:

            person_name = photo["person_name"]

            # Check whether person already exists.

            if person_name not in person_ids:

                cursor.execute(
                    """
                    SELECT person_id
                    FROM persons
                    WHERE LOWER(TRIM(person_name)) =
                          LOWER(TRIM(%s))
                    LIMIT 1
                    """,
                    (person_name,)
                )

                existing_person = cursor.fetchone()

                if existing_person:

                    person_id = existing_person[0]

                    print(
                        "\nUsing existing person:",
                        person_name,
                        "| ID:",
                        person_id
                    )

                else:

                    cursor.execute(
                        """
                        INSERT INTO persons
                        (person_name, description)
                        VALUES (%s, %s)
                        """,
                        (
                            person_name,
                            "Registered through bulk personal dataset import"
                        )
                    )

                    person_id = cursor.lastrowid

                    new_people += 1

                    print(
                        "\nNew person registered:",
                        person_name,
                        "| ID:",
                        person_id
                    )

                person_ids[person_name] = person_id

            else:

                person_id = person_ids[person_name]

            # Skip duplicate photographs.

            if photo["image_hash"] in existing_hashes:

                duplicate_photos += 1

                print(
                    "Duplicate skipped:",
                    photo["media_name"]
                )

                continue

            # --------------------------------------------------
            # INSERT IMAGE INTO MEDIA TABLE
            # --------------------------------------------------

            cursor.execute(
                """
                INSERT INTO media
                (
                    media_name,
                    media_type,
                    media_data,
                    mime_type,
                    file_size,
                    uploaded_by
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    photo["media_name"],
                    "Image",
                    photo["media_data"],
                    photo["mime_type"],
                    len(photo["media_data"]),
                    uploaded_by
                )
            )

            media_id = cursor.lastrowid

            # --------------------------------------------------
            # STORE FACE EMBEDDING
            # --------------------------------------------------

            embedding_json = json.dumps(
                np.asarray(
                    photo["embedding"],
                    dtype=float
                ).tolist()
            )

            cursor.execute(
                """
                INSERT INTO face_embeddings
                (
                    person_id,
                    embedding_data,
                    model_name
                )
                VALUES (%s, %s, %s)
                """,
                (
                    person_id,
                    embedding_json,
                    "InsightFace buffalo_l"
                )
            )

            embedding_id = cursor.lastrowid

            # --------------------------------------------------
            # LINK IMAGE AND PERSON
            # --------------------------------------------------

            cursor.execute(
                """
                INSERT INTO media_faces
                (
                    media_id,
                    person_id,
                    embedding_id,
                    timestamp_seconds,
                    confidence_score
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    media_id,
                    person_id,
                    embedding_id,
                    None,
                    photo["confidence"]
                )
            )

            existing_hashes.add(photo["image_hash"])

            imported_photos += 1

            print(
                "Imported:",
                photo["media_name"],
                "| Person ID:",
                person_id
            )

        connection.commit()

        # --------------------------------------------------
        # FINAL REPORT
        # --------------------------------------------------

        print("\n===================================")
        print("BULK DATASET IMPORT COMPLETED")
        print("===================================")

        print("New people registered:", new_people)

        print("Photographs processed:", len(prepared_photos))

        print("Photographs imported:", imported_photos)

        print("Duplicate photographs skipped:", duplicate_photos)

        print("Invalid photographs skipped:", len(skipped_photos))

        print("\nPerson IDs:")

        for name, person_id in person_ids.items():

            print(name, ":", person_id)

        if skipped_photos:

            print("\nSkipped photographs:")

            for filename, reason in skipped_photos:

                print(filename, "|", reason)

    except Exception as error:

        connection.rollback()

        print("\nIMPORT FAILED:", error)

        print("Database changes have been rolled back.")

    finally:

        cursor.close()
        connection.close()


# --------------------------------------------------
# RUN IMPORTER
# --------------------------------------------------

if __name__ == "__main__":

    import_personal_dataset()