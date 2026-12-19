import cv2
import os
import numpy as np
from insightface.app import FaceAnalysis

print("Initializing InsightFace model...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

image_folder = r"C:\AI\AI_Multimedia_Intelligence\dataset\images"

image_names = [
    "sample.jpg",
    "sample2.jpg",
    "sample3.jpg"
]

print("\nStarting Face Embedding Extraction...\n")

for image_name in image_names:

    image_path = os.path.join(image_folder, image_name)

    image = cv2.imread(image_path)

    if image is None:
        print("Unable to read:", image_name)
        continue

    faces = app.get(image)

    print("Image:", image_name)
    print("Faces Detected:", len(faces))

    for index, face in enumerate(faces):

        embedding = face.normed_embedding

        print("Face Number:", index + 1)
        print("Embedding Dimensions:", len(embedding))
        print("First 10 Embedding Values:")
        print(embedding[:10])

        print("Embedding Extraction Successful!")

    print("-" * 50)

print("\nFace Embedding Extraction Completed!")