#!/usr/bin/env python
"""把 5 角色 × 4 对象的权限矩阵跑成一张表并打印。

用法（在仓库根目录执行）：
    python scripts/matrix_report.py

每一格直接调用 tests/test_permission_matrix.py 里对应的用例函数，
所以表里的 PASS/FAIL 就是真实用例结果，不是另写一套判定逻辑。

退出码：0 = 20 格全 PASS；1 = 有 FAIL。
"""
from __future__ import annotations

import os
import sys
import traceback

os.environ.setdefault("SALES_SCOPE_DATABASE_URL", "sqlite+pysqlite:///:memory:")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.models import Base  # noqa: E402
from app.models.sales import Contract, FollowUp, Lead, Quotation  # noqa: E402
from app.scope.query import apply_sales_scope  # noqa: E402
from tests import test_permission_matrix as matrix  # noqa: E402
from tests.conftest import (  # noqa: E402
    MEMBER_MGR,
    REP_1,
    REP_2,
    SITE_A1,
    SITE_MGR_1,
    SUP_1,
    SYS_ADMIN,
    make_user,
)
from tests.dataset import build_dataset  # noqa: E402

ROLES = ["sales_rep", "sales_supervisor", "site_manager", "member_manager", "sys_admin"]

OBJECTS = [
    ("线索", "lead", Lead),
    ("跟进", "follow_up", FollowUp),
    ("报价", "quotation", Quotation),
    ("合同", "contract", Contract),
]

CASE_NAMES = {
    ("sales_rep", "lead"): "test_matrix_rep_lead",
    ("sales_rep", "follow_up"): "test_matrix_rep_follow_up",
    ("sales_rep", "quotation"): "test_matrix_rep_quotation",
    ("sales_rep", "contract"): "test_matrix_rep_contract",
    ("sales_supervisor", "lead"): "test_matrix_sup_lead",
    ("sales_supervisor", "follow_up"): "test_matrix_sup_follow_up",
    ("sales_supervisor", "quotation"): "test_matrix_sup_quotation",
    ("sales_supervisor", "contract"): "test_matrix_sup_contract",
    ("site_manager", "lead"): "test_matrix_site_lead",
    ("site_manager", "follow_up"): "test_matrix_site_follow_up",
    ("site_manager", "quotation"): "test_matrix_site_quotation",
    ("site_manager", "contract"): "test_matrix_site_contract",
    ("member_manager", "lead"): "test_matrix_member_lead",
    ("member_manager", "follow_up"): "test_matrix_member_follow_up",
    ("member_manager", "quotation"): "test_matrix_member_quotation",
    ("member_manager", "contract"): "test_matrix_member_contract",
    ("sys_admin", "lead"): "test_matrix_admin_lead",
    ("sys_admin", "follow_up"): "test_matrix_admin_follow_up",
    ("sys_admin", "quotation"): "test_matrix_admin_quotation",
    ("sys_admin", "contract"): "test_matrix_admin_contract",
}

LABEL_KEYS = ["own", "other", "public", "site2", "handover", "handover_unsigned"]


def _users():
    """五种角色的代表用户（身份模块给出的 AuthUser）。"""
    return {
        "sales_rep": make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,)),
        "sales_supervisor": make_user(
            "sales_supervisor",
            user_id=SUP_1,
            site_id=SITE_A1,
            team_member_ids=(SUP_1, REP_1, REP_2),
        ),
        "site_manager": make_user(
            "site_manager", user_id=SITE_MGR_1, site_id=SITE_A1, team_member_ids=(SITE_MGR_1,)
        ),
        "member_manager": make_user(
            "member_manager", user_id=MEMBER_MGR, site_id=SITE_A1, team_member_ids=(MEMBER_MGR,)
        ),
        "sys_admin": make_user("sys_admin", user_id=SYS_ADMIN, site_id=SITE_A1, team_member_ids=(SYS_ADMIN,)),
    }


def _visible_labels(session, user, model, obj_key, data):
    """该用户在该对象上能看到的「线索标签」集合（子对象按其所属线索归类）。"""
    stmt = apply_sales_scope(select(model), user, obj_key)
    rows = list(session.execute(stmt).scalars().all())
    visible_ids = {row.id for row in rows}
    labels = set()
    for label in LABEL_KEYS:
        lead = data[label]
        if model is Lead:
            if lead.id in visible_ids:
                labels.add(label)
        else:
            if any(row.lead_id == lead.id and row.id in visible_ids for row in rows):
                labels.add(label)
    return labels, len(rows)


def main() -> int:
    eng = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    users = _users()

    results = []
    failures = 0
    for role in ROLES:
        for obj_label, obj_key, model in OBJECTS:
            case = CASE_NAMES[(role, obj_key)]
            func = getattr(matrix, case)
            with Session(eng) as session:
                data = build_dataset(session)
                try:
                    func(session, data)
                    status = "PASS"
                    detail = ""
                except AssertionError as exc:
                    status = "FAIL"
                    detail = str(exc).splitlines()[0] if str(exc) else "断言失败"
                    failures += 1
                except Exception:  # noqa: BLE001
                    status = "ERROR"
                    detail = traceback.format_exc().splitlines()[-1]
                    failures += 1
                labels, n = _visible_labels(session, users[role], model, obj_key, data)
            results.append((role, obj_label, obj_key, status, case, sorted(labels), n, detail))

    print("权限矩阵：5 角色 × 4 对象（每格 1 个真实用例，PASS/FAIL 即用例执行结果）")
    print("=" * 118)
    print(f"{'角色':<20}" + "".join(f"{obj[0]:<26}" for obj in OBJECTS))
    print("-" * 118)
    for role in ROLES:
        cells = []
        for obj_label, _obj_key, _ in OBJECTS:
            rec = next(r for r in results if r[0] == role and r[1] == obj_label)
            case = rec[4]
            short = case.replace("test_matrix_", "")
            cells.append(f"{rec[3]} ({short})".ljust(26))
        print(f"{role:<20}" + "".join(cells))
    print("-" * 118)
    print()
    print("逐格明细：角色 × 对象 | 用例 | 结果 | 可见数据标签 | 可见行数")
    for role, obj_label, _obj_key, status, case, labels, n, detail in results:
        label_text = ",".join(labels) if labels else "(无)"
        print(f"  {role:<20} x {obj_label:<4} | {case:<32} | {status:<5} | {label_text:<40} | {n}")
        if detail:
            print(f"      失败原因: {detail}")
    print()
    print(f"合计 {len(results)} 格，PASS {len(results) - failures}，FAIL {failures}")
    print(
        "规则：顾问=本人名下+公海；主管=本团队成员名下+公海；会所负责人=本会所 site_id 全部；"
    )
    print(
        "      会员经理=已交接给本人且已签约企业相关（跟进/参观/报价不可见）；系统管理员=本 org 全量。"
    )
    print("跨 org 记录与软删除记录对所有角色一律不可见（AC4）。")
    eng.dispose()
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
