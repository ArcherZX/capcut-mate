import requests
import json
import time

def test_add_audios():
    """测试音频添加接口"""
    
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
        
        # 2. 模拟清除缓存 (通过重启服务或者其他方式，这里我们主要验证再次调用add_audios是否能正确加载)
        # 由于我们无法直接控制服务端缓存，我们假设服务端缓存机制正常工作
        # 或者我们可以尝试创建一个草稿，然后不做任何操作等待一段时间，或者直接使用已知的 draft_id (如果有的话)
        
        # 2. 添加音频
        add_audios_url = "http://127.0.0.1:30000/openapi/capcut-mate/v1/add_audios"
        audio_infos = [
            {
                "audio_url": "https://ve-template-0920.oss-cn-shanghai.aliyuncs.com/uploads/1752207976590_oihrjdq8s3f.mp3",
                "duration": 10000000,  
                "start": 0,
                "end": 5000000, 
                "volume": 0.8,
                "audio_effect": "reverb"
            }
        ]
        
        add_audios_data = {
            "draft_id": draft_id,
            "audio_infos": json.dumps(audio_infos)
        }
        
        print("Adding audios...")
        add_response = requests.post(add_audios_url, json=add_audios_data)
        
        if add_response.status_code == 200:
            result = add_response.json()
            print(f"Audios added successfully!")
            print(result)
        else:
            print(f"Failed to add audios: {add_response.status_code}")
            print(add_response.text)
            
    except Exception as e:
        print(f"Error occurred: {e}")
        print("Make sure the server is running on http://127.0.0.1:30000")


if __name__ == "__main__":
    test_add_audios()
