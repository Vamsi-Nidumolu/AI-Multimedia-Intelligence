import cv2
import os
import csv
import json
import numpy as np

from insightface.app import FaceAnalysis
from modules.database_connection import create_connection


# --------------------------------------------------
# 1. INITIALIZE AI MODEL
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
# 2. DEFINE FILE PATHS
# --------------------------------------------------

video_path = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\videos\sample.mp4"
)

query_image_path = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\query_images\query.jpg"
)

output_folder = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\video_matching_results"
)

os.makedirs(output_folder, exist_ok=True)


# --------------------------------------------------
# 3. EXTRACT QUERY FACE EMBEDDING
# --------------------------------------------------

print("\nProcessing query photograph...")

query_image = cv2.imread(query_image_path)

if query_image is None:
    raise SystemExit("Query photograph could not be loaded!")

query_faces = app.get(query_image)

if len(query_faces) == 0:
    raise SystemExit("No face found in query photograph!")

query_embedding = query_faces[0].embedding

query_embedding = query_embedding / np.linalg.norm(query_embedding)

print("Query face embedding extracted successfully!")


# --------------------------------------------------
# 4. CONNECT TO MYSQL DATABASE
# --------------------------------------------------

connection = create_connection()

if connection is None:
    raise SystemExit("Database connection failed!")

cursor = connection.cursor(dictionary=True)


# --------------------------------------------------
# 5. RETRIEVE STORED FACE EMBEDDINGS
# --------------------------------------------------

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

stored_embeddings = cursor.fetchall()

if not stored_embeddings:
    raise SystemExit("No stored face embeddings found!")

print("\nStored face embeddings:", len(stored_embeddings))


# --------------------------------------------------
# 6. FIND VIDEO RECORD IN DATABASE
# --------------------------------------------------

cursor.execute("""
    SELECT media_id, media_name
    FROM media
    WHERE media_name = 'sample.mp4'
      AND media_type = 'Video'
""")

video_record = cursor.fetchone()

if video_record is None:
    raise SystemExit("Video record not found in database!")

video_media_id = video_record["media_id"]

print("Video Database ID:", video_media_id)


# --------------------------------------------------
# 7. REFRESH PREVIOUS MATCHING RESULTS
# --------------------------------------------------

cursor.execute("""
    DELETE FROM media_faces
    WHERE media_id = %s
""", (video_media_id,))

connection.commit()

print("Previous video matching results cleared.")


# --------------------------------------------------
# 8. OPEN VIDEO
# --------------------------------------------------

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    raise SystemExit("Unable to open video!")

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

frame_interval = max(1, round(fps * 2))

print("\nStarting AI video face recognition...")


# --------------------------------------------------
# 9. PROCESS VIDEO FRAMES AND MATCH FACES
# --------------------------------------------------

frame_number = 0
matched_frames = 0
total_matches = 0

results = []

# Initial experimental threshold.
# This must be validated using both matching and
# non-matching people before real-world use.
similarity_threshold = 60.0


while True:

    ret, frame = cap.read()

    if not ret:
        break

    if frame_number % frame_interval == 0:

        timestamp = frame_number / fps if fps > 0 else 0

        detected_faces = app.get(frame)

        print(
            "\nTimestamp:",
            round(timestamp, 2),
            "seconds | Detected faces:",
            len(detected_faces)
        )

        frame_has_match = False

        for face_index, face in enumerate(detected_faces, start=1):

            video_embedding = face.embedding

            video_embedding = (
                video_embedding /
                np.linalg.norm(video_embedding)
            )

            best_score = -1
            best_embedding_id = None
            best_person_id = None
            best_person_name = None

            # Compare video face with every stored embedding

            for stored in stored_embeddings:

                stored_embedding = np.array(
                    json.loads(stored["embedding_data"]),
                    dtype=np.float32
                )

                stored_embedding = (
                    stored_embedding /
                    np.linalg.norm(stored_embedding)
                )

                similarity = np.dot(
                    video_embedding,
                    stored_embedding
                )

                similarity_percent = float(similarity * 100)

                if similarity_percent > best_score:

                    best_score = similarity_percent

                    best_embedding_id = stored["embedding_id"]
                    best_person_id = stored["person_id"]
                    best_person_name = stored["person_name"]

            # Check whether the best match crosses the threshold

            if best_score >= similarity_threshold:

                frame_has_match = True
                total_matches += 1

                x1, y1, x2, y2 = face.bbox.astype(int)

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                label = (
                    f"{best_person_name}: "
                    f"{best_score:.2f}%"
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(25, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                print(
                    "MATCH FOUND:",
                    best_person_name,
                    "| Similarity:",
                    round(best_score, 2),
                    "%"
                )

                # Store matching result in MySQL

                cursor.execute("""
                    INSERT INTO media_faces (
                        media_id,
                        person_id,
                        embedding_id,
                        timestamp_seconds,
                        confidence_score
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    video_media_id,
                    best_person_id,
                    best_embedding_id,
                    round(timestamp, 2),
                    round(best_score, 2)
                ))

                results.append({
                    "frame_number": frame_number,
                    "timestamp_seconds": round(timestamp, 2),
                    "person_id": best_person_id,
                    "person_name": best_person_name,
                    "similarity_percent": round(best_score, 2),
                    "embedding_id": best_embedding_id
                })

            else:

                print(
                    "No reliable match above the experimental threshold."
                )

        if frame_has_match:

            matched_frames += 1

            output_path = os.path.join(
                output_folder,
                f"matched_frame_{frame_number}.jpg"
            )

            cv2.imwrite(output_path, frame)

    frame_number += 1


# --------------------------------------------------
# 10. SAVE RESULTS TO DATABASE
# --------------------------------------------------

connection.commit()

cap.release()


# --------------------------------------------------
# 11. GENERATE CSV REPORT
# --------------------------------------------------

csv_path = os.path.join(
    output_folder,
    "video_face_matching_report.csv"
)

fieldnames = [
    "frame_number",
    "timestamp_seconds",
    "person_id",
    "person_name",
    "similarity_percent",
    "embedding_id"
]

with open(csv_path, "w", newline="") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


# --------------------------------------------------
# 12. DISPLAY FINAL SUMMARY
# --------------------------------------------------

print("\n" + "=" * 55)
print("AI VIDEO FACE RECOGNITION SUMMARY")
print("=" * 55)

print("Video Name:", video_record["media_name"])
print("Video Database ID:", video_media_id)
print("Total Video Frames:", total_frames)
print("Total Sampled Frames:", len(range(0, total_frames, frame_interval)))
print("Frames With Matching Faces:", matched_frames)
print("Total Matching Face Detections:", total_matches)

print("\nMatching Results:")

for result in results:

    print(
        result["person_name"],
        "| Timestamp:",
        result["timestamp_seconds"],
        "seconds | Similarity:",
        result["similarity_percent"],
        "%"
    )

print("\nAnnotated Frames Saved:", output_folder)
print("CSV Report Saved:", csv_path)

print("\nResults Successfully Stored in MySQL!")

cursor.close()
connection.close()

print("\nAI Video Face Recognition Completed Successfully!")