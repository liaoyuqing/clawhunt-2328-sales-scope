"""FastAPI 应用入口。

启动：uvicorn app.main:app --host <host> --port <port>（监听地址由部署方决定，代码内不写死）
"""
from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import router as sales_router

app = FastAPI(
    title="会员空间平台 · 招商数据范围控制",
    version="1.0.0",
    description="招商线索 / 跟进 / 参观 / 报价 / 合同的行级范围过滤与公海脱敏",
)

app.include_router(sales_router)


@app.get("/healthz")
def healthz() -> dict:
    """存活探针：不查业务表，不返回任何业务数据。"""
    return {"status": "ok"}
