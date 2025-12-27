import requests
import json
import time

BASE_URL = "http://127.0.0.1:30000/openapi/capcut-mate/v1"

def test_add_captions():
    print("1. Creating draft...")
    create_response = requests.post(
        f"{BASE_URL}/create_draft",
        json={"width": 1920, "height": 1080}
    )
    assert create_response.status_code == 200
    draft_id = create_response.json()["draft_id"]
    print(f"Draft created: {draft_id}")

    print("2. Adding captions...")
    captions = [
        {
            "start": 0,
            "end": 2000000,
            "text": "Hello World",
            "font_size": 30
        },
        {
            "start": 2000000,
            "end": 4000000,
            "text": "Second Caption",
            "font_size": 40
        }
    ]
    
    add_captions_response = requests.post(
        f"{BASE_URL}/add_captions",
        json={
            "draft_id": draft_id,
            "captions": json.dumps(captions),
            "text_color": "#ffffff",
            "font_size": 20
        }
    )
    
    if add_captions_response.status_code == 200:
        result = add_captions_response.json()
        print("Captions added successfully!")
        print(f"Response: {result}")
        assert result["draft_id"] == draft_id
        assert len(result["text_ids"]) == 2
    else:
        print(f"Failed to add captions: {add_captions_response.text}")
        exit(1)

if __name__ == "__main__":
    test_add_captions()
