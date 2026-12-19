import cv2
import os
from insightface.app import FaceAnalysis

# Initialize AI model
app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

# Image folder
image_folder = r"C:\AI\AI_Multimedia_Intelligence\dataset\images"

# Output folder
output_folder = r"C:\AI\AI_Multimedia_Intelligence\dataset\detected_faces"

os.makedirs(output_folder, exist_ok=True)

image_names = [
    "sample.jpg",
    "sample2.jpg",
    "sample3.jpg"
]

for image_name in image_names:

    image_path = os.path.join(image_folder, image_name)

    image = cv2.imread(image_path)

    if image is None:
        print("Unable to read:", image_name)
        continue

    # Detect faces
    faces = app.get(image)

    print("\nImage:", image_name)
    print("Total Faces Detected:", len(faces))

    # Draw bounding boxes
    for face in faces:

        x1, y1, x2, y2 = face.bbox.astype(int)

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

    # Save output
    output_path = os.path.join(
        output_folder,
        "detected_" + image_name
    )

    cv2.imwrite(output_path, image)

    print("Detection result saved:", output_path)

print("\nFace Detection Process Completed!")