import cv2
import json
import numpy as np
import os

from PIL import Image
from io import BytesIO
from insightface.app import FaceAnalysis
from modules.database_connection import create_connection


# 1. Load AI model

print("Loading InsightFace model...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)


# 2. Load query image

query_path = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\query_images\query.jpg"
)

query_image = cv2.imread(query_path)

if query_image is None:
    raise SystemExit("Query image not found!")

query_faces = app.get(query_image)

if len(query_faces) != 1:
    raise SystemExit(
        "Please use a query image containing exactly one detectable face."
    )

query_embedding = query_faces[0].normed_embedding

print("Query face processed successfully!")


# 3. Connect to database

connection = create_connection()

if connection is None:
    raise SystemExit("Database connection failed!")

cursor = connection.cursor()


# 4. Retrieve stored embeddings and media

cursor.execute("""
    SELECT
        fe.embedding_id,
        fe.person_id,
        fe.embedding_data,
        m.media_id,
        m.media_name,
        m.media_type,
        m.media_data
    FROM face_embeddings fe
    JOIN media_faces mf
        ON fe.embedding_id = mf.embedding_id
    JOIN media m
        ON mf.media_id = m.media_id
""")

records = cursor.fetchall()


# 5. Compare faces

results = []

for record in records:

    embedding_id = record[0]
    person_id = record[1]
    embedding_data = record[2]
    media_id = record[3]
    media_name = record[4]
    media_type = record[5]
    media_data = record[6]

    if isinstance(embedding_data, str):
        stored_embedding = np.array(
            json.loads(embedding_data),
            dtype=np.float32
        )
    else:
        stored_embedding = np.array(
            embedding_data,
            dtype=np.float32
        )

    similarity = np.dot(
        query_embedding,
        stored_embedding
    )

    results.append({
        "person_id": person_id,
        "media_id": media_id,
        "media_name": media_name,
        "media_type": media_type,
        "similarity": float(similarity),
        "media_data": media_data
    })


# 6. Sort matching results

results.sort(
    key=lambda item: item["similarity"],
    reverse=True
)


# 7. Display matching photographs

print("\n" + "=" * 60)
print("MATCHING PHOTOGRAPH SEARCH RESULTS")
print("=" * 60)

image_results = [
    result for result in results
    if result["media_type"] == "Image"
]

print("Total photographs searched:", len(image_results))

for index, result in enumerate(image_results, start=1):

    print("\nResult:", index)
    print("Image:", result["media_name"])
    print("Person ID:", result["person_id"])
    print(
        "Similarity:",
        round(result["similarity"] * 100, 2),
        "%"
    )

    # Convert database binary data into an image
    image = Image.open(
        BytesIO(result["media_data"])
    )

    # Display image
    image.show()


# 8. Display summary

print("\n" + "=" * 60)
print("SEARCH SUMMARY")
print("=" * 60)

print("Total matching image candidates:", len(image_results))

print("\nImage search completed successfully!")


# 9. Close database connection

cursor.close()
connection.close()

print("Database connection closed.")