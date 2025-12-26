from src.utils.logger import logger
import src.pyJianYingDraft as draft
from src.utils.draft_cache import DRAFT_CACHE, get_draft
from src.utils import helper
from exceptions import CustomException, CustomError
import config
import os


def save_draft(draft_id: str) -> str:
    """
    保存剪映草稿的业务逻辑
    
    Args:
        draft_id: 草稿ID
    
    Returns:
        draft_id: 草稿ID
        message: 响应消息，如果成功就返回"草稿保存成功"，失败就返回具体错误信息
    """

    # 校验草稿ID
    script = get_draft(draft_id)
    if (not draft_id) or (not script):
        logger.info("invalid draft id: %s", draft_id)
        raise CustomException(CustomError.INVALID_DRAFT_URL)

    # 从缓存中获取草稿 (already loaded)
    # script = DRAFT_CACHE[draft_id]

    # 保存草稿
    script.save()

    logger.info(f"save draft success: %s", os.path.join(config.DRAFT_DIR, draft_id))
    return draft_id
