"""HTTP 接口层。所有查询都经由 get_sales_scope 依赖拿到的范围过滤。"""
from app.api.deps import SalesScope, get_current_user, get_sales_scope

__all__ = ["SalesScope", "get_sales_scope", "get_current_user"]
