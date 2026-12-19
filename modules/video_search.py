import cv2
import json
import numpy as np
import tempfile
import os

from insightface.app import FaceAnalysis
from modules.database_connection import create_connection


# -----------------------------------------
# 1. INITIALIZE AI MODEL
# -----------------------------------------

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)


# -----------------------------------------
# 2. VIDEO SEARCH FUNCTION
# -----------------------------------------

def search_person_in_videos(uploaded_image):

    query_image = cv2.imdecode(
        np.frombuffer(
            uploaded_image.getvalue(),
            np.uint8
        ),
        cv2.IMREAD_COLOR
    )

    if query_image is None:
        return [], "Unable to read the uploaded photograph."

    query_faces = app.get(query_image)

    if len(query_faces) == 0:
        return [], "No face detected."

    if len(query_faces) > 1:
        return [], "Upload a photograph containing one face."

    query_embedding = query_faces[0].normed_embedding

    connection = create_connection()

    if connection is None:
        return [], "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:

        # -----------------------------------------
        # 3. IDENTIFY QUERY PERSON
        # -----------------------------------------

        cursor.execute("""
            SELECT
                fe.embedding_id,
                fe.person_id,
                fe.embedding_data,
                p.person_name
            FROM face_embeddings fe
            JOIN persons p
                ON fe.person_id = p.person_id
        """)

        all_embeddings = cursor.fetchall()

        if not all_embeddings:
            return [], "No registered face embeddings found."

        best_identity_score = -1
        identified_person = None

        for stored in all_embeddings:

            stored_embedding = np.array(
                json.loads(stored["embedding_data"]),
                dtype=np.float32
            )

            norm = np.linalg.norm(stored_embedding)

            if norm == 0:
                continue

            stored_embedding = stored_embedding / norm

            similarity = float(
                np.dot(query_embedding, stored_embedding) * 100
            )

            if similarity > best_identity_score:

                best_identity_score = similarity
                identified_person = stored

        threshold = 60.0

        if (
            identified_person is None
            or best_identity_score < threshold
        ):
            return [], "No registered person could be matched confidently."

        target_person_id = identified_person["person_id"]
        target_person_name = identified_person["person_name"]

        print(
            "Searching videos for:",
            target_person_name,
            "| Person ID:",
            target_person_id
        )

        # -----------------------------------------
        # 4. GET ONLY THIS PERSON'S EMBEDDINGS
        # -----------------------------------------

        person_embeddings = []

        for stored in all_embeddings:

            if stored["person_id"] == target_person_id:

                embedding = np.array(
                    json.loads(stored["embedding_data"]),
                    dtype=np.float32
                )

                norm = np.linalg.norm(embedding)

                if norm > 0:
                    embedding = embedding / norm
                    person_embeddings.append(embedding)

        # -----------------------------------------
        # 5. RETRIEVE STORED VIDEOS
        # -----------------------------------------

        cursor.execute("""
            SELECT
                media_id,
                media_name,
                media_data
            FROM media
            WHERE media_type = 'Video'
        """)

        videos = cursor.fetchall()

    finally:

        cursor.close()
        connection.close()

    results = []

    # -----------------------------------------
    # 6. PROCESS EACH VIDEO
    # -----------------------------------------

    for video in videos:

        print("Processing video:", video["media_name"])

        temp_video_path = None

        try:

            with tempfile.NamedTemporaryFile(
                suffix=".mp4",
                delete=False
            ) as temp_file:

                temp_file.write(bytes(video["media_data"]))
                temp_video_path = temp_file.name

            cap = cv2.VideoCapture(temp_video_path)

            if not cap.isOpened():
                continue

            fps = cap.get(cv2.CAP_PROP_FPS)

            if fps <= 0:
                cap.release()
                continue

            frame_interval = max(1, round(fps * 2))

            frame_number = 0

            video_matches = []

            while True:

                ret, frame = cap.read()

                if not ret:
                    break

                if frame_number % frame_interval == 0:

                    timestamp = frame_number / fps

                    detected_faces = app.get(frame)

                    for face in detected_faces:

                        video_embedding = face.normed_embedding

                        best_score = -1

                        # Compare ONLY with the identified person

                        for person_embedding in person_embeddings:

                            similarity = float(
                                np.dot(
                                    video_embedding,
                                    person_embedding
                                ) * 100
                            )

                            if similarity > best_score:
                                best_score = similarity

                        if best_score >= threshold:

                            video_matches.append({

                                "timestamp": round(timestamp, 2),

                                "person_name": target_person_name,

                                "person_id": target_person_id,

                                "similarity": round(best_score, 2)

                            })

                frame_number += 1

            cap.release()

            if video_matches:

                results.append({

                    "media_id": video["media_id"],

                    "video_name": video["media_name"],

                    "total_matches": len(video_matches),

                    "matches": video_matches

                })

        finally:

            if temp_video_path and os.path.exists(temp_video_path):
                os.remove(temp_video_path)

    return results, None