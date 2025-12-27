import requests
import json

def test_easy_create_material():
    """测试便捷创建素材接口"""
    
    # 1. 先创建一个草稿
    create_draft_url = "http://127.0.0.1:30000/openapi/capcut-mate/v1/create_draft"
    create_draft_data = {
        "width": 1920,
        "height": 1080
    }
    
    try:
        print("Creating draft...")
        create_response = requests.post(create_draft_url, json=create_draft_data)
        
        if create_response.status_code != 200:
            print(f"Failed to create draft: {create_response.status_code}")
            print(create_response.text)
            return
            
        draft_id = create_response.json()["draft_id"]
        print(f"Draft created successfully: {draft_id}")
        
        # 2. 调用 easy_create_material
        easy_create_url = "http://127.0.0.1:30000/openapi/capcut-mate/v1/easy_create_material"
        
        # 测试数据
        audio_url = "https://ve-template-0920.oss-cn-shanghai.aliyuncs.com/uploads/1752207976590_oihrjdq8s3f.mp3"
        text_content = "Hello CapCut Mate"
        
        easy_create_data = {
            "draft_id": draft_id,
            "audio_url": audio_url,
            "text": text_content,
            "text_color": "#ff0000",
            "font_size": 30
        }
        
        print("Adding materials via easy_create_material...")
        response = requests.post(easy_create_url, json=easy_create_data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"Materials added successfully!")
            print(result)
        else:
            print(f"Failed to add materials: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"Error occurred: {e}")
        print("Make sure the server is running on http://127.0.0.1:30000")

if __name__ == "__main__":
    test_easy_create_material()
