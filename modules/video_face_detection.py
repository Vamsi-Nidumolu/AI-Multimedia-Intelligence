import cv2
import os
import csv
from insightface.app import FaceAnalysis


# 1. Initialize AI model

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


# 2. Video paths

video_path = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\videos\sample.mp4"
)

output_folder = (
    r"C:\AI\AI_Multimedia_Intelligence"
    r"\dataset\video_detection_results"
)

os.makedirs(output_folder, exist_ok=True)


# 3. Open video

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    raise SystemExit("Unable to open video!")

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

duration = total_frames / fps if fps > 0 else 0

print("\nVideo Information")
print("FPS:", fps)
print("Total Frames:", total_frames)
print("Duration:", round(duration, 2), "seconds")


# 4. Process video frames

frame_interval = max(1, round(fps * 2))

frame_number = 0
detected_frames = 0

results = []

print("\nStarting video face detection...\n")

while True:

    ret, frame = cap.read()

    if not ret:
        break

    if frame_number % frame_interval == 0:

        timestamp = frame_number / fps if fps > 0 else 0

        faces = app.get(frame)

        print(
            "Timestamp:",
            round(timestamp, 2),
            "seconds | Faces:",
            len(faces)
        )

        if len(faces) > 0:

            detected_frames += 1

            for face_index, face in enumerate(faces, start=1):

                x1, y1, x2, y2 = face.bbox.astype(int)

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    f"Face {face_index}",
                    (x1, max(25, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                results.append({
                    "frame_number": frame_number,
                    "timestamp_seconds": round(timestamp, 2),
                    "face_number": face_index
                })

            output_path = os.path.join(
                output_folder,
                f"frame_{frame_number}.jpg"
            )

            cv2.imwrite(output_path, frame)

    frame_number += 1


# 5. Release video

cap.release()


# 6. Save detection results

csv_path = os.path.join(
    output_folder,
    "video_face_detection_results.csv"
)

with open(csv_path, "w", newline="") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "frame_number",
            "timestamp_seconds",
            "face_number"
        ]
    )

    writer.writeheader()
    writer.writerows(results)


# 7. Display summary

print("\n" + "=" * 50)
print("VIDEO FACE DETECTION SUMMARY")
print("=" * 50)

print("Total video frames:", total_frames)
print("Frames sampled:", len(range(0, total_frames, frame_interval)))
print("Frames containing faces:", detected_frames)
print("Total face detections:", len(results))

print("Processed frames saved:", output_folder)
print("CSV report saved:", csv_path)

print("\nVideo Face Detection Completed Successfully!")