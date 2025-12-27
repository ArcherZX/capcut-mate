import os
import shutil
import time
import logging
from datetime import datetime, timedelta

import sys

# 脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# 添加项目根目录到 sys.path 以便导入 config
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.append(PROJECT_ROOT)

try:
    from config import DRAFT_DIR
except ImportError:
    # 如果导入失败，回退到默认路径
    DRAFT_DIR = os.path.join(PROJECT_ROOT, "output", "draft")

LOG_FILE = os.path.join(SCRIPT_DIR, "cleanup.log")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# 目标目录 (使用 config 中的 DRAFT_DIR，自动适配不同环境)
TARGET_DIR = DRAFT_DIR

def cleanup_drafts():
    """
    清理超过48小时的草稿文件夹
    """
    if not os.path.exists(TARGET_DIR):
        logging.warning(f"目录不存在: {TARGET_DIR}")
        return

    # 当前时间
    now = time.time()
    # 48小时前的阈值
    threshold = now - (48 * 3600)
    
    logging.info(f"开始清理任务，目标目录: {TARGET_DIR}")
    logging.info(f"清理阈值: {datetime.fromtimestamp(threshold)}")

    deleted_count = 0
    error_count = 0

    try:
        # 遍历目录
        for item in os.listdir(TARGET_DIR):
            item_path = os.path.join(TARGET_DIR, item)
            
            # 只处理目录
            if not os.path.isdir(item_path):
                continue

            try:
                # 获取创建时间 (Windows上 getctime 是创建时间)
                creation_time = os.path.getctime(item_path)
                
                if creation_time < threshold:
                    logging.info(f"发现过期草稿: {item}, 创建时间: {datetime.fromtimestamp(creation_time)}")
                    # 删除文件夹及其所有内容
                    shutil.rmtree(item_path)
                    logging.info(f"已删除: {item}")
                    deleted_count += 1
            except Exception as e:
                logging.error(f"处理 {item} 时出错: {str(e)}")
                error_count += 1
                
    except Exception as e:
        logging.error(f"遍历目录时出错: {str(e)}")

    logging.info(f"清理完成. 删除: {deleted_count}, 错误: {error_count}")

if __name__ == "__main__":
    cleanup_drafts()
