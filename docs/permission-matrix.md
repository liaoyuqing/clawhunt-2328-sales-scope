# 权限矩阵表：5 角色 × 4 对象

范围过滤由 `app/scope/query.py` 的 `apply_sales_scope(stmt, user, entity)` 实现，
FastAPI 侧由 `app/api/deps.py` 的 `get_sales_scope` 依赖提供。

每一格都对应 `tests/test_permission_matrix.py` 里的**一个独立用例**，
用 `python scripts/matrix_report.py` 可以把矩阵跑成表打印（PASS/FAIL 就是用例执行结果）。

## 1. 矩阵总览

| 角色 \ 对象 | 线索 | 跟进 | 报价 | 合同 |
| --- | --- | --- | --- | --- |
| `sales_rep` 顾问 | 本人名下 + 公海 | 本人名下 + 公海线索下的跟进 | 本人名下 | 本人名下 |
| `sales_supervisor` 主管 | 本团队成员名下 + 公海 | 本团队成员名下 + 公海 | 本团队成员名下 | 本团队成员名下 |
| `site_manager` 会所负责人 | 本 site_id 全部 | 本 site_id 全部 | 本 site_id 全部 | 本 site_id 全部 |
| `member_manager` 会员经理 | 已交接本人且已签约 | 不可见 | 不可见 | 已交接本人且已签约 |
| `sys_admin` 系统管理员 | 本 org 全部 | 本 org 全部 | 本 org 全部 | 本 org 全部 |

横贯所有 20 格的硬规则：

- **跨 org 一律不可见**（AC4）：`apply_sales_scope` 永远先加 `org_id == user.org_id`。
- **软删除不可见**：`deleted_at` 非空的记录对所有角色都查不到。
- **越权按 id 访问一律 404**（AC2）：路由层拿不到记录就返回 404，响应体与「id 不存在」完全一致。

## 2. 逐格用例索引

| # | 角色 | 对象 | 用例名 | 断言要点 |
| --- | --- | --- | --- | --- |
| 1 | sales_rep | 线索 | `test_matrix_rep_lead` | 本人 + 公海可见；他人名下、另一团队、跨 org、软删除不可见 |
| 2 | sales_rep | 跟进 | `test_matrix_rep_follow_up` | 本人线索与公海线索下的跟进可见；他人名下与跨 org 不可见 |
| 3 | sales_rep | 报价 | `test_matrix_rep_quotation` | 本人名下报价可见；他人名下不可见 |
| 4 | sales_rep | 合同 | `test_matrix_rep_contract` | 本人名下合同可见；他人名下不可见 |
| 5 | sales_supervisor | 线索 | `test_matrix_sup_lead` | 团队两名顾问名下 + 公海可见；另一团队不可见 |
| 6 | sales_supervisor | 跟进 | `test_matrix_sup_follow_up` | 团队名下 + 公海跟进可见；跨 org 不可见 |
| 7 | sales_supervisor | 报价 | `test_matrix_sup_quotation` | 团队两名顾问的报价都可见 |
| 8 | sales_supervisor | 合同 | `test_matrix_sup_contract` | 团队两名顾问的合同都可见 |
| 9 | site_manager | 线索 | `test_matrix_site_lead` | 本会所全部可见；另一会所与跨 org 不可见 |
| 10 | site_manager | 跟进 | `test_matrix_site_follow_up` | 本会所全部跟进可见；跨 org 不可见 |
| 11 | site_manager | 报价 | `test_matrix_site_quotation` | 本会所全部报价可见 |
| 12 | site_manager | 合同 | `test_matrix_site_contract` | 本会所全部合同可见 |
| 13 | member_manager | 线索 | `test_matrix_member_lead` | 已交接且已签约的线索可见；未签约与未交接不可见 |
| 14 | member_manager | 跟进 | `test_matrix_member_follow_up` | 全部不可见（跟进不属于「签约企业相关」） |
| 15 | member_manager | 报价 | `test_matrix_member_quotation` | 全部不可见（报价不属于「签约企业相关」） |
| 16 | member_manager | 合同 | `test_matrix_member_contract` | 只读已交接且 `status=signed` 的合同 |
| 17 | sys_admin | 线索 | `test_matrix_admin_lead` | 本 org 全量可见；跨 org 与软删除不可见 |
| 18 | sys_admin | 跟进 | `test_matrix_admin_follow_up` | 本 org 全量可见；跨 org 不可见 |
| 19 | sys_admin | 报价 | `test_matrix_admin_quotation` | 本 org 全量可见 |
| 20 | sys_admin | 合同 | `test_matrix_admin_contract` | 本 org 全量可见（含未签约合同） |

## 3. 字段级与列级规则

| 场景 | 返回字段 | 脱敏 |
| --- | --- | --- |
| 公海线索对顾问 / 主管 | 企业名、行业、来源、进入公海时间、`id` | 手机号只显示后 4 位，其余用星号；不返回 `owner_id` |
| 本人名下线索对顾问 | 全部线索字段 | 手机号不脱敏 |
| 会所负责人 / 系统管理员 | 全部线索字段 | 不脱敏 |
| 会员经理 | 已交接给本人的签约企业线索 | 不适用（只见已签约企业） |

手机号脱敏函数 `app/scope/masking.py::mask_phone` 的边界值：

| 输入 | 输出 | 说明 |
| --- | --- | --- |
| `None` | `None` | 不返回空星号串 |
| `""` / 全空格 | `None` | 同上 |
| 长度 ≤ 4 | 原样返回 | 不足 4 位无法截取后 4 位 |
| 长度 5 | `"*2345"` | 1 颗星 + 后 4 位 |
| 11 位手机号 | `"*******1234"` | 7 颗星 + 后 4 位 |

## 4. 与验收标准的对应

| 验收标准 | 对应用例 |
| --- | --- |
| AC1 权限矩阵 5 角色 × 4 对象每格都有测试且全部通过 | 本表 20 个用例，见 `tests/test_permission_matrix.py` |
| AC2 顾问按 id 请求他人名下线索返回 404 | `tests/test_scope_rules.py::test_ac2_rep_reads_other_owner_lead_returns_404`（查询层为空）+ `tests/test_api_scope.py::test_api_get_other_owner_lead_returns_404`（接口层 404）+ `test_api_get_nonexistent_lead_returns_404`（两者响应体一致） |
| AC3 公海线索对顾问返回的手机号只含后 4 位明文 | `test_ac3_public_pool_phone_masked_for_rep` + `test_ac3_public_pool_phone_masked`（接口层）+ `test_ac3_mask_phone_boundary_values` |
| AC4 跨 org 查询返回空结果 | `test_ac4_cross_org_returns_empty`（5 类对象参数化）+ `test_ac4_cross_org_lead_not_visible_to_rep` + `test_ac4_cross_org_follow_up_not_visible` |
