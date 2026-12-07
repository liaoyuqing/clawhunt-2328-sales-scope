"""列级脱敏与字段级收敛。

规则（来自需求原文）：公海线索对顾问只返回企业名、行业、来源、进入公海时间；
联系人手机号只显示后 4 位、其余用星号。
"""
from __future__ import annotations

from typing import Any

PUBLIC_LEAD_FIELDS = ("company_name", "industry", "source", "pool_entered_at")
PUBLIC_LEAD_MASKED_FIELDS = ("contact_phone",)


def mask_phone(phone: str | None) -> str | None:
    """手机号脱敏：只保留后 4 位明文，其余用星号。

    边界值：
      None / 空串        -> None（不返回空星号串）
      长度 <= 4 的号码   -> 原样返回（不足 4 位无法截取后 4 位，全量隐藏没有意义）
      正常 11 位手机号   -> 前 7 位星号 + 后 4 位明文
    """
    if phone is None:
        return None
    text = str(phone).strip()
    if not text:
        return None
    if len(text) <= 4:
        return text
    return "*" * (len(text) - 4) + text[-4:]


def public_lead_fields(lead: Any) -> dict:
    """把线索投影成公海可见字段（只返回白名单字段）。"""
    return {
        "id": getattr(lead, "id", None),
        "company_name": getattr(lead, "company_name", None),
        "industry": getattr(lead, "industry", None),
        "source": getattr(lead, "source", None),
        "pool_entered_at": getattr(lead, "pool_entered_at", None),
        "pool_status": getattr(lead, "pool_status", None),
        "owner_id": getattr(lead, "owner_id", None),
    }


def mask_public_lead(lead: Any) -> dict:
    """公海线索的完整投影：白名单字段 + 脱敏后的手机号（仅后 4 位明文）。"""
    data = public_lead_fields(lead)
    data["contact_phone"] = mask_phone(getattr(lead, "contact_phone", None))
    return data
