import io

import pandas as pd
import streamlit as st
from PIL import Image, UnidentifiedImageError

from modules.database_connection import create_connection
from modules.image_search import search_person
from modules.video_search import search_person_in_videos
from modules.person_registration import register_person
from modules.person_registration_service import register_person_with_photos
from modules.unified_search import unified_person_search
from modules.media_management import (
    add_media,
    get_all_media,
    update_media_name,
    delete_media,
)


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Multimedia Intelligence",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# 2. APPLICATION HEADER
# --------------------------------------------------

st.title("🤖 AI-Powered Multimedia Intelligence System")
st.subheader("AI-Based Face Recognition Across Images and Videos")

st.write(
    "Upload media, register people, search for people using photographs, "
    "and discover where a person appears in stored images and videos."
)

st.divider()


# --------------------------------------------------
# 3. DATABASE CONNECTION
# --------------------------------------------------

connection = create_connection()

if connection is None:
    st.error("Unable to connect to MySQL database.")
    st.stop()

cursor = connection.cursor(dictionary=True)


# --------------------------------------------------
# 4. SAVE SEARCH HISTORY FUNCTION
# --------------------------------------------------

def save_search_history(matched_photos=0, matched_videos=0):
    history_cursor = connection.cursor()

    try:
        history_cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE username = %s
            LIMIT 1
            """,
            ("admin",),
        )

        user_record = history_cursor.fetchone()

        if user_record is None:
            return False, "Admin user not found."

        searched_by = user_record[0]

        history_cursor.execute(
            """
            INSERT INTO search_history
            (searched_by, matched_photos, matched_videos)
            VALUES (%s, %s, %s)
            """,
            (searched_by, matched_photos, matched_videos),
        )

        connection.commit()
        return True, "Search history saved successfully."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        history_cursor.close()


# --------------------------------------------------
# 5. DATABASE STATISTICS
# --------------------------------------------------

cursor.execute("SELECT COUNT(*) AS total_media FROM media")
total_media = cursor.fetchone()["total_media"]

cursor.execute(
    "SELECT COUNT(*) AS total_images FROM media "
    "WHERE media_type = 'Image'"
)
total_images = cursor.fetchone()["total_images"]

cursor.execute(
    "SELECT COUNT(*) AS total_videos FROM media "
    "WHERE media_type = 'Video'"
)
total_videos = cursor.fetchone()["total_videos"]

cursor.execute("SELECT COUNT(*) AS total_persons FROM persons")
total_persons = cursor.fetchone()["total_persons"]


# --------------------------------------------------
# 6. DATABASE OVERVIEW
# --------------------------------------------------

st.header("📊 Database Overview")

stat1, stat2, stat3, stat4 = st.columns(4)
stat1.metric("Total Media", total_media)
stat2.metric("Photographs", total_images)
stat3.metric("Videos", total_videos)
stat4.metric("Registered Persons", total_persons)

st.divider()


# --------------------------------------------------
# 7. SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Media Library",
        "Media Management",
        "Person Registration",
        "Person Search",
        "Video Search",
        "Unified AI Search",
        "Search History",
    ],
)


# --------------------------------------------------
# 8. DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.header("Welcome to the AI Dashboard")

    st.write(
        "AI-Powered Multimedia Intelligence and Face Recognition System"
    )

    media_records = get_all_media()
    dashboard_total_media = len(media_records)

    dashboard_total_images = sum(
        1 for item in media_records
        if item["media_type"] == "Image"
    )

    dashboard_total_videos = sum(
        1 for item in media_records
        if item["media_type"] == "Video"
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Media", dashboard_total_media)
    col2.metric("Total Images", dashboard_total_images)
    col3.metric("Total Videos", dashboard_total_videos)

    st.success("MySQL database connected successfully!")

    st.info(
        "Select a module from the left sidebar to explore "
        "the application's features."
    )


# --------------------------------------------------
# 9. MEDIA LIBRARY
# --------------------------------------------------

elif page == "Media Library":

    st.header("Stored Media Library")

    cursor.execute(
        """
        SELECT
            media_id,
            media_name,
            media_type,
            file_size,
            upload_date
        FROM media
        ORDER BY media_id DESC
        """
    )

    media_records = cursor.fetchall()

    if media_records:
        media_df = pd.DataFrame(
            media_records,
            columns=[
                "Media ID",
                "Media Name",
                "Media Type",
                "File Size (Bytes)",
                "Upload Date",
            ],
        )

        st.dataframe(media_df, use_container_width=True)
        st.metric("Total Stored Media", len(media_records))

    else:
        st.info("No media files found in the database.")


# --------------------------------------------------
# 10. MEDIA MANAGEMENT
# --------------------------------------------------

elif page == "Media Management":

    st.header("📁 Media Management")

    st.write(
        "Upload, view, preview, rename and delete "
        "images and videos stored in MySQL."
    )

    media_records = get_all_media()

    count_media = len(media_records)
    count_images = sum(
        1 for item in media_records
        if item["media_type"] == "Image"
    )
    count_videos = sum(
        1 for item in media_records
        if item["media_type"] == "Video"
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Media", count_media)
    col2.metric("Total Images", count_images)
    col3.metric("Total Videos", count_videos)

    st.divider()
    st.subheader("Upload New Media")

    uploaded_files = st.file_uploader(
        "Choose images or videos",
        type=["jpg", "jpeg", "png", "mp4", "avi", "mov"],
        accept_multiple_files=True,
        key="media_management_upload",
    )

    if st.button("Upload Media"):

        if uploaded_files:
            for uploaded_file in uploaded_files:
                success, message = add_media(
                    uploaded_file,
                    username="admin",
                )

                if success:
                    st.success(f"{uploaded_file.name}: {message}")
                else:
                    st.error(f"{uploaded_file.name}: {message}")

            st.rerun()

        else:
            st.warning("Please select at least one file.")

    st.divider()
    st.subheader("Stored Media Library")

    media_records = get_all_media()

    if media_records:

        for media in media_records:

            with st.expander(
                f"{media['media_id']} - {media['media_name']}"
            ):

                media_connection = create_connection()

                if media_connection is None:
                    st.error("Database connection failed.")
                    continue

                media_cursor = media_connection.cursor()

                try:
                    media_cursor.execute(
                        """
                        SELECT media_data
                        FROM media
                        WHERE media_id = %s
                        """,
                        (media["media_id"],),
                    )
                    media_result = media_cursor.fetchone()

                finally:
                    media_cursor.close()
                    media_connection.close()

                if media_result is None:
                    st.warning("Media file not found.")
                    continue

                media_data = bytes(media_result[0])

                if media["media_type"] == "Image":
                    try:
                        image = Image.open(io.BytesIO(media_data))
                        image.load()

                        st.image(
                            image,
                            caption=media["media_name"],
                            width=300,
                        )

                    except (
                        UnidentifiedImageError,
                        OSError,
                        ValueError,
                    ):
                        st.error(
                            f"Unable to preview {media['media_name']}. "
                            "The stored file is not a valid supported image."
                        )

                        st.download_button(
                            "Download Original Image",
                            data=media_data,
                            file_name=media["media_name"],
                            key=f"download_{media['media_id']}",
                        )

                elif media["media_type"] == "Video":
                    st.video(media_data)

                st.write("Media ID:", media["media_id"])
                st.write("Media Type:", media["media_type"])
                st.write("File Size:", media["file_size"], "bytes")
                st.write("Uploaded:", media["upload_date"])

                st.divider()
                st.write("Update Media Name")

                new_name = st.text_input(
                    "New filename",
                    value=media["media_name"],
                    key=f"rename_{media['media_id']}",
                )

                if st.button(
                    "Update Name",
                    key=f"update_{media['media_id']}",
                ):
                    if not new_name.strip():
                        st.warning("Filename cannot be empty.")
                    else:
                        success, message = update_media_name(
                            media["media_id"],
                            new_name.strip(),
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                if st.button(
                    "Delete Media",
                    key=f"delete_{media['media_id']}",
                ):
                    success, message = delete_media(media["media_id"])

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

    else:
        st.info("No media files available.")


# --------------------------------------------------
# 11. PERSON REGISTRATION
# --------------------------------------------------

elif page == "Person Registration":

    st.header("👤 Person Registration")

    st.write(
        "Register a person using their photographs. "
        "InsightFace will automatically detect faces, "
        "extract embeddings and store the information in MySQL."
    )

    st.subheader("Register a New Person")

    with st.form("person_registration_form"):

        person_name = st.text_input(
            "Person Name",
            placeholder="Enter the person's name"
        )

        description = st.text_area(
            "Description",
            placeholder="Enter additional information"
        )

        uploaded_files = st.file_uploader(
            "Upload Person Photographs",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True
        )

        submit_registration = st.form_submit_button(
            "Register Person"
        )

    if submit_registration:

        if not person_name.strip():

            st.warning("Please enter a person's name.")

        elif not uploaded_files:

            st.warning("Please upload at least one photograph.")

        else:

            with st.spinner(
                "Detecting faces and registering person..."
            ):

                success, result = register_person_with_photos(
                    person_name,
                    description,
                    uploaded_files
                )

            if success:

                st.success(
                    "Person registered successfully!"
                )

                st.write("Generated Person ID:", result)

                st.info(
                    "Photographs and face embeddings "
                    "have been saved in the database."
                )

                st.rerun()

            else:

                st.error(
                    "Registration failed: " + str(result)
                )

    st.divider()

    st.subheader("Registered Persons")

    cursor.execute(
        """
        SELECT
            person_id,
            person_name,
            description,
            created_at
        FROM persons
        ORDER BY person_id DESC
        """
    )

    registered_persons = cursor.fetchall()

    if registered_persons:

        persons_df = pd.DataFrame(
            registered_persons,
            columns=[
                "person_id",
                "person_name",
                "description",
                "created_at"
            ]
        )

        st.dataframe(
            persons_df,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Total Registered Persons",
            len(registered_persons)
        )

    else:

        st.info("No persons registered yet.")

# --------------------------------------------------
# 12. PERSON SEARCH
# --------------------------------------------------

elif page == "Person Search":

    st.header("AI Person Search")

    st.write(
        "Upload a photograph to search for the same person "
        "in your stored image database. Use only photographs "
        "you have permission to process."
    )

    uploaded_image = st.file_uploader(
        "Upload a query photograph",
        type=["jpg", "jpeg", "png"],
        key="person_search_upload",
    )

    if uploaded_image is not None:

        st.image(
            uploaded_image,
            caption="Query Photograph",
            width=250,
        )

        if st.button("Search for Person"):

            with st.spinner("AI is analyzing the photograph..."):
                results, error = search_person(uploaded_image)

            if error:
                st.error(error)

            else:
                threshold = 60.0

                matches = [
                    result for result in results
                    if result["similarity"] >= threshold
                ]

                history_saved, history_message = save_search_history(
                    matched_photos=len(matches),
                    matched_videos=0,
                )

                if not history_saved:
                    st.warning(
                        "Search completed, but history could not be saved: "
                        + history_message
                    )

                st.subheader("Search Results")
                st.metric("Matching Photographs", len(matches))

                

                if matches:

                    # Display the highest similarity candidate
                    best_match = matches[0]

                    st.success("Best Matching Candidate")

                    col1, col2 = st.columns([1, 2])

                    with col1:
                        st.image(
                            best_match["media_data"],
                            caption="Best Matching Photograph",
                            width=250,
                        )

                    with col2:
                        st.write("Person Name:", best_match["person_name"])
                        st.write("Person ID:", best_match["person_id"])
                        st.write("Photograph:", best_match["media_name"])

                        st.metric(
                            "Highest Similarity",
                            f'{best_match["similarity"]}%'
                        )

                    st.divider()

                    st.subheader("All Matching Photographs")

                    for result in matches:

                        col1, col2 = st.columns([1, 2])

                        with col1:
                            st.image(
                                result["media_data"],
                                caption=result["media_name"],
                                width=220,
                            )

                        with col2:
                            st.write("Person Name:", result["person_name"])
                            st.write("Person ID:", result["person_id"])
                            st.write("Photograph:", result["media_name"])

                            st.write(
                                "Similarity:",
                                f'{result["similarity"]}%'
                            )

                        st.divider()

                else:
                    st.warning("No matching photographs found.")

# --------------------------------------------------
# 13. VIDEO SEARCH
# --------------------------------------------------

elif page == "Video Search":

    st.header("🎥 AI Video Search")

    st.write(
        "Upload a person's photograph to search for that person "
        "inside your stored videos. Use only photographs and videos "
        "you have permission to process."
    )

    uploaded_image = st.file_uploader(
        "Upload a query photograph",
        type=["jpg", "jpeg", "png"],
        key="video_search_upload",
    )

    if uploaded_image is not None:

        st.image(
            uploaded_image,
            caption="Query Photograph",
            width=250,
        )

        if st.button("Search in Videos"):

            with st.spinner(
                "AI is analyzing stored videos. Please wait..."
            ):
                results, error = search_person_in_videos(uploaded_image)

            if error:
                st.error(error)

            else:
                matching_videos = len(results)

                total_matches = sum(
                    result["total_matches"]
                    for result in results
                )

                history_saved, history_message = save_search_history(
                    matched_photos=0,
                    matched_videos=matching_videos,
                )

                if not history_saved:
                    st.warning(
                        "Search completed, but history could not be saved: "
                        + history_message
                    )

                if results:
                    st.subheader("Video Search Results")

                    col1, col2 = st.columns(2)
                    col1.metric(
                        "Videos Containing Matches",
                        matching_videos,
                    )
                    col2.metric(
                        "Matching Face Detections",
                        total_matches,
                    )

                    for result in results:
                        st.divider()
                        st.subheader(result["video_name"])

                        st.write(
                            "Matching face detections:",
                            result["total_matches"],
                        )

                        for match in result["matches"]:
                            st.write(
                                f"Person: {match['person_name']} | "
                                f"Timestamp: {match['timestamp']} seconds | "
                                f"Similarity: {match['similarity']}%"
                            )

                else:
                    st.warning(
                        "No matching faces found in the stored videos."
                    )

# --------------------------------------------------
# 14. UNIFIED AI SEARCH
# --------------------------------------------------

elif page == "Unified AI Search":

    st.header("Unified AI Photo and Video Search")

    st.write(
        "Upload one person's photograph to search for that "
        "person across all stored photographs and videos."
    )

    uploaded_image = st.file_uploader(
        "Upload a query photograph",
        type=["jpg", "jpeg", "png"],
        key="unified_search_upload",
    )

    if uploaded_image is not None:

        st.image(
            uploaded_image,
            caption="Query Photograph",
            width=250,
        )

        if st.button("Start Unified AI Search"):

            with st.spinner(
                "AI is searching all stored photographs and videos. Please wait..."
            ):

                results, error = unified_person_search(uploaded_image)

            if error:

                st.error(error)

            else:

                matching_images = results["matching_images"]
                matching_videos = results["matching_videos"]
                summary = results["summary"]

                history_saved, history_message = save_search_history(
                    matched_photos=summary["total_photos"],
                    matched_videos=summary["total_videos"],
                )

                if not history_saved:
                    st.warning(
                        "Search completed, but history could not be saved: "
                        + history_message
                    )

                st.success("Unified AI Search Completed!")

                st.subheader("Search Summary")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Matching Photographs",
                    summary["total_photos"],
                )

                col2.metric(
                    "Matching Videos",
                    summary["total_videos"],
                )

                col3.metric(
                    "Video Face Matches",
                    summary["total_video_matches"],
                )

                # ----------------------------------
                # DISPLAY PHOTO RESULTS
                # ----------------------------------

                st.divider()
                st.subheader("Matching Photographs")

                if matching_images:

                    for result in matching_images:

                        col1, col2 = st.columns([1, 2])

                        with col1:
                            st.image(
                                result["media_data"],
                                caption=result["media_name"],
                                width=220,
                            )

                        with col2:
                            st.write("Person:", result["person_name"])
                            st.write("Person ID:", result["person_id"])
                            st.write("Photograph:", result["media_name"])

                            st.metric(
                                "Similarity",
                                f'{result["similarity"]}%',
                            )

                else:
                    st.info("No matching photographs found.")

                # ----------------------------------
                # DISPLAY VIDEO RESULTS
                # ----------------------------------

                st.divider()
                st.subheader("Matching Videos")

                if matching_videos:

                    for video in matching_videos:

                        st.write("Video:", video["video_name"])

                        st.write(
                            "Total matching face detections:",
                            video["total_matches"],
                        )

                        for match in video["matches"]:

                            st.write(
                                "Person: "
                                + match["person_name"]
                                + " | Person ID: "
                                + str(match["person_id"])
                                + " | Timestamp: "
                                + str(match["timestamp"])
                                + " seconds"
                                + " | Similarity: "
                                + str(match["similarity"])
                                + "%"
                            )

                        st.divider()

                else:
                    st.info("No matching faces found in stored videos.")
# --------------------------------------------------
# 14. SEARCH HISTORY
# --------------------------------------------------

elif page == "Search History":

    st.header("Search History")

    cursor.execute(
        """
        SELECT
            search_id,
            searched_by,
            search_date,
            matched_photos,
            matched_videos
        FROM search_history
        ORDER BY search_date DESC
        """
    )

    history_records = cursor.fetchall()

    if history_records:
        history_df = pd.DataFrame(history_records)

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True,
        )

        total_searches = len(history_records)

        total_matched_photos = sum(
            row["matched_photos"] for row in history_records
        )

        total_matched_videos = sum(
            row["matched_videos"] for row in history_records
        )

        st.divider()

        col1, col2, col3 = st.columns(3)
        col1.metric("Recorded Searches", total_searches)
        col2.metric("Matched Photographs", total_matched_photos)
        col3.metric("Matched Videos", total_matched_videos)

    else:
        st.info("No search history available yet.")


# --------------------------------------------------
# 15. CLOSE DATABASE CONNECTION
# --------------------------------------------------

cursor.close()
connection.close()
