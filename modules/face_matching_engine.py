import cv2
import json
import numpy as np

from insightface.app import FaceAnalysis
from modules.database_connection import create_connection


# --------------------------------------------------
# 1. LOAD AI FACE RECOGNITION MODEL
# --------------------------------------------------

print("Loading InsightFace model...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

print("AI Model Loaded Successfully!")


# --------------------------------------------------
# 2. LOAD QUERY IMAGE
# --------------------------------------------------

query_image_path = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\query_images\query.jpg"
)

query_image = cv2.imread(query_image_path)

if query_image is None:
    print("Error: Query image could not be loaded.")
    raise SystemExit

print("\nQuery image loaded successfully!")


# --------------------------------------------------
# 3. DETECT FACE IN QUERY IMAGE
# --------------------------------------------------

query_faces = app.get(query_image)

if len(query_faces) == 0:
    print("No face detected in query image.")
    raise SystemExit

if len(query_faces) > 1:
    print("Multiple faces detected.")
    print("Please use an image containing only one face.")
    raise SystemExit

query_embedding = query_faces[0].normed_embedding

print("Face detected successfully!")
print("Query embedding dimensions:", len(query_embedding))


# --------------------------------------------------
# 4. CONNECT TO MYSQL DATABASE
# --------------------------------------------------

connection = create_connection()

if connection is None:
    print("Database connection failed!")
    raise SystemExit

cursor = connection.cursor()

print("\nConnected to MySQL database!")


# --------------------------------------------------
# 5. RETRIEVE STORED FACE EMBEDDINGS
# --------------------------------------------------

cursor.execute(
    """
    SELECT
        fe.embedding_id,
        fe.person_id,
        fe.embedding_data,
        m.media_id,
        m.media_name,
        m.media_type
    FROM face_embeddings fe
    JOIN media_faces mf
        ON fe.embedding_id = mf.embedding_id
    JOIN media m
        ON mf.media_id = m.media_id
    """
)

stored_records = cursor.fetchall()

print("Stored face embeddings:", len(stored_records))


# --------------------------------------------------
# 6. COMPARE USING COSINE SIMILARITY
# --------------------------------------------------

results = []

for record in stored_records:

    embedding_id = record[0]
    person_id = record[1]
    stored_embedding_data = record[2]
    media_id = record[3]
    media_name = record[4]
    media_type = record[5]

    if isinstance(stored_embedding_data, str):
        stored_embedding = np.array(
            json.loads(stored_embedding_data),
            dtype=np.float32
        )
    else:
        stored_embedding = np.array(
            stored_embedding_data,
            dtype=np.float32
        )

    similarity = np.dot(
        query_embedding,
        stored_embedding
    ) / (
        np.linalg.norm(query_embedding)
        * np.linalg.norm(stored_embedding)
    )

    similarity_percentage = float(similarity * 100)

    results.append({
        "person_id": person_id,
        "media_id": media_id,
        "media_name": media_name,
        "media_type": media_type,
        "embedding_id": embedding_id,
        "similarity": similarity_percentage
    })


# --------------------------------------------------
# 7. SORT RESULTS BY SIMILARITY
# --------------------------------------------------

results.sort(
    key=lambda item: item["similarity"],
    reverse=True
)


# --------------------------------------------------
# 8. DISPLAY MATCHING RESULTS
# --------------------------------------------------

print("\n" + "=" * 60)
print("AI FACE MATCHING RESULTS")
print("=" * 60)

for result in results:

    print("\nPerson ID:", result["person_id"])
    print("Media Name:", result["media_name"])
    print("Media Type:", result["media_type"])
    print("Similarity Score:", round(result["similarity"], 2), "%")


# --------------------------------------------------
# 9. DISPLAY SUMMARY
# --------------------------------------------------

print("\n" + "=" * 60)
print("SEARCH SUMMARY")
print("=" * 60)

print("Total stored faces compared:", len(results))

if results:
    print("Best matching image:", results[0]["media_name"])
    print(
        "Highest similarity score:",
        round(results[0]["similarity"], 2),
        "%"
    )

print("\nFace Matching Process Completed!")


# --------------------------------------------------
# 10. CLOSE DATABASE CONNECTION
# --------------------------------------------------

cursor.close()
connection.close()

print("Database connection closed.")