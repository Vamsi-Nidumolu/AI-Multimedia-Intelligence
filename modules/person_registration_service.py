import cv2
import json
import numpy as np

from functools import lru_cache
from insightface.app import FaceAnalysis

from modules.database_connection import create_connection


# --------------------------------------------------
# LOAD INSIGHTFACE MODEL
# --------------------------------------------------

@lru_cache(maxsize=1)
def load_face_model():

    print("Loading InsightFace model...")

    face_app = FaceAnalysis(
        name="buffalo_l",
        providers=["CPUExecutionProvider"]
    )

    face_app.prepare(
        ctx_id=-1,
        det_size=(640, 640)
    )

    print("InsightFace model loaded successfully!")

    return face_app


# --------------------------------------------------
# REGISTER PERSON WITH PHOTOGRAPHS
# --------------------------------------------------

def register_person_with_photos(
    person_name,
    description,
    uploaded_files,
    username="admin"
):

    if not person_name or not person_name.strip():
        return False, "Please enter a person's name."

    if not uploaded_files:
        return False, "Please upload at least one photograph."

    face_app = load_face_model()

    validated_photos = []

    # Validate every photograph before database insertion.

    for uploaded_file in uploaded_files:

        image_bytes = uploaded_file.getvalue()

        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )

        image = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if image is None:
            return False, (
                "Unable to read photograph: "
                + uploaded_file.name
            )

        faces = face_app.get(image)

        if len(faces) != 1:
            return False, (
                uploaded_file.name
                + " must contain exactly one detectable face. "
                + "Detected faces: "
                + str(len(faces))
            )

        embedding = faces[0].normed_embedding

        if embedding is None or len(embedding) != 512:
            return False, (
                "Invalid face embedding in "
                + uploaded_file.name
            )

        validated_photos.append({
            "name": uploaded_file.name,
            "data": image_bytes,
            "mime_type": (
                uploaded_file.type or "image/jpeg"
            ),
            "embedding": embedding,
            "confidence": float(faces[0].det_score)
        })

    # Connect to MySQL.

    connection = create_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:

        # Find the uploader account.

        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE username = %s
            LIMIT 1
            """,
            (username,)
        )

        user_record = cursor.fetchone()

        if user_record is None:
            raise Exception(
                "Uploader account not found."
            )

        uploaded_by = user_record[0]

        # Create person record.

        cursor.execute(
            """
            INSERT INTO persons
            (person_name, description)
            VALUES (%s, %s)
            """,
            (
                person_name.strip(),
                description.strip()
            )
        )

        person_id = cursor.lastrowid

        # Save photographs and face embeddings.

        for photo in validated_photos:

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
                    photo["name"],
                    "Image",
                    photo["data"],
                    photo["mime_type"],
                    len(photo["data"]),
                    uploaded_by
                )
            )

            media_id = cursor.lastrowid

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

        connection.commit()

        return True, person_id

    except Exception as error:

        connection.rollback()

        return False, str(error)

    finally:

        cursor.close()
        connection.close()