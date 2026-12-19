# AI Multimedia Intelligence

## Project Overview

AI Multimedia Intelligence is an AI-powered multimedia
management and search application designed to detect,
recognize and retrieve faces from images and videos
using computer vision and deep learning.

## Key Features

- Interactive Streamlit dashboard
- Image and video upload
- Face detection and recognition
- Facial embedding extraction
- Person registration
- Image-based person search
- Video-based person search with timestamps
- Face similarity matching
- Multimedia management
- Search history
- MySQL database integration

## Technologies Used

- Python 3.10
- Streamlit
- OpenCV
- InsightFace
- ONNX Runtime
- NumPy
- Pandas
- MySQL
- Plotly
- Python-dotenv

## System Architecture

Media Upload → Face Detection → Feature Extraction
→ Database Storage → Similarity Matching → Search Results

## Project Structure

    AI-Multimedia-Intelligence/
    ├── database/
    │   └── schema.sql
    ├── modules/
    ├── app.py
    ├── requirements.txt
    ├── .env.example
    ├── .gitignore
    └── README.md

## Installation and Setup

1. Clone the repository:

       git clone https://github.com/Vamsi-Nidumolu/AI-Multimedia-Intelligence.git

2. Open the project directory:

       cd AI-Multimedia-Intelligence

3. Install the required dependencies:

       pip install -r requirements.txt

4. Import database/schema.sql using MySQL Workbench.

5. Create a .env file using .env.example as a template
   and configure your MySQL credentials.

6. Run the Streamlit application:

       streamlit run app.py

## Applications

- Multimedia organization
- Image and video indexing
- Digital media retrieval
- Computer vision research
- Consent-based face recognition

## Privacy and Security

Personal photographs, videos, facial embeddings and
database credentials are excluded from this repository.

Use only media that you have permission to process.

## Author

N.V.S.S. Vamsi Krishna

B.Sc Computer Science Graduate

Interests: Artificial Intelligence, Machine Learning,
Data Science and Computer Vision.