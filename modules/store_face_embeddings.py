from tkinter import image_names

import cv2
import json
import os
from insightface.app import FaceAnalysis
from modules.database_connection import create_connection

# Database connection
connection = create_connection()

if connection is None:
    raise ConnectionError("MySQL database connection failed.")

cursor = connection.cursor()

# Load AI face recognition model
print("Loading InsightFace model...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

# Project settings
image_folder = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "dataset",
    "images"
)

image_names = os.listdir(image_folder)
person_id = 1

print("\nStarting Embedding Storage...\n")

for image_name in image_names:

    image_path = os.path.join(image_folder, image_name)

    image = cv2.imread(image_path)

    if image is None:
        print("Unable to read:", image_name)
        continue

    # Find media record in database
    cursor.execute(
        "SELECT media_id FROM media WHERE media_name = %s",
        (image_name,)
    )

    media_record = cursor.fetchone()

    if media_record is None:
        print("Media record not found:", image_name)
        continue

    media_id = media_record[0]

    # Detect faces
    faces = app.get(image)

    print("Image:", image_name)
    print("Faces detected:", len(faces))

    for face in faces:

        # Extract normalized 512-dimensional embedding
        embedding = face.normed_embedding

        # Convert NumPy values into JSON-compatible values
        embedding_json = json.dumps(
            embedding.astype(float).tolist()
        )

        # Store embedding
        cursor.execute(
            """
            INSERT INTO face_embeddings
            (person_id, embedding_data, model_name)
            VALUES (%s, %s, %s)
            """,
            (person_id, embedding_json, "InsightFace buffalo_l")
        )

        embedding_id = cursor.lastrowid

        # Link embedding with its original image
        cursor.execute(
            """
            INSERT INTO media_faces
            (media_id, person_id, embedding_id, timestamp_seconds)
            VALUES (%s, %s, %s, %s)
            """,
            (media_id, person_id, embedding_id, 0)
        )

        print("Embedding stored successfully!")
        print("Media ID:", media_id)
        print("Embedding ID:", embedding_id)
        print("Person ID:", person_id)
        print("Embedding dimensions:", len(embedding))

    print("-" * 50)

# Save database changes
connection.commit()

cursor.close()
connection.close()

print("\nAll Face Embeddings Stored Successfully!")