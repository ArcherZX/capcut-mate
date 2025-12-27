import requests
import json
import time

BASE_URL = "http://127.0.0.1:30000/openapi/capcut-mate/v1"

def test_add_masks():
    print("1. Creating draft...")
    create_response = requests.post(
        f"{BASE_URL}/create_draft",
        json={"width": 1920, "height": 1080}
    )
    assert create_response.status_code == 200
    draft_id = create_response.json()["draft_id"]
    print(f"Draft created: {draft_id}")

    print("2. Adding video to get a segment...")
    video_infos = [
        {
            "video_url": "https://dowload-1315996929.cos.ap-shanghai.myqcloud.com/Fangdder%E4%BD%BF%E7%94%A8%E6%95%99%E7%A8%8B_20251201_13212923.mp4",
            "width": 1920,
            "height": 1080,
            "start": 0,
            "end": 5000000
        }
    ]
    
    add_video_response = requests.post(
        f"{BASE_URL}/add_videos",
        json={
            "draft_id": draft_id,
            "video_infos": json.dumps(video_infos)
        }
    )
    assert add_video_response.status_code == 200
    video_data = add_video_response.json()
    print(f"Add video response: {video_data}")
    segment_ids = video_data.get("segment_ids")
    if not segment_ids:
        print("Error: No segment_ids in response")
        exit(1)
    print(f"Video added, segment_ids: {segment_ids}")

    print("3. Adding mask...")
    add_mask_response = requests.post(
        f"{BASE_URL}/add_masks",
        json={
            "draft_id": draft_id,
            "segment_ids": segment_ids,
            "name": "圆形",
            "width": 300,
            "height": 300,
            "feather": 20
        }
    )
    
    if add_mask_response.status_code == 200:
        mask_data = add_mask_response.json()
        print("Mask added successfully!")
        print(f"Response: {mask_data}")
        assert mask_data["draft_id"] == draft_id
        assert mask_data["masks_added"] == 1
    else:
        print(f"Failed to add mask: {add_mask_response.text}")
        exit(1)

if __name__ == "__main__":
    test_add_masks()
