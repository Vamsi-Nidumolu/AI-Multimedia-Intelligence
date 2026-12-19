from modules.image_search import search_person
from modules.video_search import search_person_in_videos


def unified_person_search(uploaded_image):

    # ----------------------------------
    # 1. SEARCH STORED PHOTOGRAPHS
    # ----------------------------------

    print("Starting image search...")

    image_results, image_error = search_person(uploaded_image)

    if image_error:
        return None, image_error

    threshold = 60.0

    matching_images = [
        result for result in image_results
        if result["similarity"] >= threshold
    ]

    # ----------------------------------
    # 2. SEARCH STORED VIDEOS
    # ----------------------------------

    print("Starting video search...")

    video_results, video_error = search_person_in_videos(uploaded_image)

    if video_error:
        return None, video_error

    # ----------------------------------
    # 3. CALCULATE SUMMARY
    # ----------------------------------

    total_photos = len(matching_images)

    total_videos = len(video_results)

    total_video_matches = sum(
        video["total_matches"]
        for video in video_results
    )

    # ----------------------------------
    # 4. COMBINE RESULTS
    # ----------------------------------

    combined_results = {

        "matching_images": matching_images,

        "matching_videos": video_results,

        "summary": {
            "total_photos": total_photos,
            "total_videos": total_videos,
            "total_video_matches": total_video_matches
        }
    }

    return combined_results, None