import cv2
import json
import numpy as np

from PIL import Image
from insightface.app import FaceAnalysis

from modules.database_connection import create_connection


# Initialize InsightFace model

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)


def search_person(uploaded_image):

    image = Image.open(uploaded_image).convert("RGB")

    image_array = np.array(image)

    image_array = cv2.cvtColor(
        image_array,
        cv2.COLOR_RGB2BGR
    )

    faces = app.get(image_array)

    if len(faces) == 0:
        return [], "No face detected in the uploaded photograph."

    if len(faces) > 1:
        return [], "Multiple faces detected. Please upload a photograph containing one face."

    query_embedding = faces[0].embedding

    query_embedding = (
        query_embedding / np.linalg.norm(query_embedding)
    )

    connection = create_connection()

    if connection is None:
        return [], "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            fe.embedding_id,
            fe.person_id,
            fe.embedding_data,
            p.person_name,
            m.media_id,
            m.media_name,
            m.media_data,
            m.mime_type
        FROM face_embeddings fe
        JOIN persons p
            ON fe.person_id = p.person_id
        JOIN media_faces mf
            ON fe.embedding_id = mf.embedding_id
        JOIN media m
            ON mf.media_id = m.media_id
        WHERE m.media_type = 'Image'
    """)

    records = cursor.fetchall()

    results = []

    for record in records:

        stored_embedding = np.array(
            json.loads(record["embedding_data"]),
            dtype=np.float32
        )

        stored_embedding = (
            stored_embedding / np.linalg.norm(stored_embedding)
        )

        similarity = np.dot(
            query_embedding,
            stored_embedding
        )

        results.append({
    "person_id": record["person_id"],
    "person_name": record["person_name"],
    "media_name": record["media_name"],
    "media_data": record["media_data"],
    "media_id": record["media_id"],
    "similarity": round(float(similarity * 100), 2)
  })

    cursor.close()
    connection.close()

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return results, None