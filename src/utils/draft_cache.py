from collections import OrderedDict
import src.pyJianYingDraft as draft
from typing import Dict, Optional
import os
import config

# Modify global variable, use OrderedDict to implement LRU cache, limit the maximum number to 10000
DRAFT_CACHE: Dict[str, 'draft.ScriptFile'] = OrderedDict()  # Use Dict for type hinting
MAX_CACHE_SIZE = 10000

def update_cache(key: str, value: 'draft.ScriptFile') -> None:
    """Update LRU cache"""
    if key in DRAFT_CACHE:
        # 如果当前key已经存在，就删除旧的
        DRAFT_CACHE.pop(key)
    elif len(DRAFT_CACHE) >= MAX_CACHE_SIZE:
        print(f"{key}, Cache is full, deleting the least recently used item")
        # 如果缓存已满，就删除最近最少使用的项（即第一个项）
        DRAFT_CACHE.popitem()
    # 添加到缓存的末尾（最近使用的）
    DRAFT_CACHE[key] = value

def get_draft(draft_id: str) -> Optional['draft.ScriptFile']:
    """Get draft from cache or load from disk"""
    if draft_id in DRAFT_CACHE:
        return DRAFT_CACHE[draft_id]
    
    # Try to load from disk
    draft_content_path = os.path.join(config.DRAFT_DIR, draft_id, "draft_content.json")
    if os.path.exists(draft_content_path):
        try:
            script = draft.ScriptFile.load_template(draft_content_path)
            update_cache(draft_id, script)
            return script
        except Exception as e:
            print(f"Failed to load draft {draft_id}: {e}")
            return None
    return None