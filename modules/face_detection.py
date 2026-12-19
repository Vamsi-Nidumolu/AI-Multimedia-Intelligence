from insightface.app import FaceAnalysis

print("Initializing InsightFace...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

print("Loading AI model...")

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

print("AI Face Detection Model Loaded Successfully!")