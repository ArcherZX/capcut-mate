from pydantic import BaseModel, Field


class SaveDraftRequest(BaseModel):
    """创建草稿请求参数"""
    draft_id: str = Field(default="", description="草稿ID")


class SaveDraftResponse(BaseModel):
    """创建草稿响应参数"""
    draft_id: str = Field(default="", description="草稿ID")
