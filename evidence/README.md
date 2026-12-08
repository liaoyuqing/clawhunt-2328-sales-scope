# 取证说明

本目录是本单的真实实测日志，全部由实际执行的命令产生，末尾均标注 `[EXIT CODE]`。

| 文件 | 命令 | 环境 | EXIT |
| --- | --- | --- | --- |
| pytest-sqlite.log | python -m pytest -q | 内存 SQLite | 0 |
| pytest-verbose.log | python -m pytest -v | 内存 SQLite | 0 |
| permission-matrix.log | python scripts/matrix_report.py | 内存 SQLite | 0 |
| ac-demo.log | python scripts/ac_demo.py | 内存 SQLite | 0 |
| ruff.log | python -m ruff check . | — | 0 |
| pytest-postgresql16.log | python -m pytest -q | 真实 PostgreSQL 16.16 测试库 | 0 |
| postgres16-migration.log | pg16-check.py + alembic upgrade head + 建表核验 | 真实 PostgreSQL 16.16 | 0 |
| clean-clone-pytest.log | python -m pytest -q | 从源码归档解压的干净 clone | 0 |
| clean-clone-matrix.log | python scripts/matrix_report.py | 从源码归档解压的干净 clone | 0 |
| clean-clone-ruff.log | python -m ruff check . | 从源码归档解压的干净 clone | 0 |
| child-phone-leak-repro.log | python scripts/repro_child_phone_leak.py | 内存 SQLite | 0（泄漏点 0） |
| repo-anonymous-access.log | curl 匿名访问仓库 / tarball / raw 文件 | 无 Authorization 头 | 全部 200 |

说明：

- 干净 clone 的三个日志记录的是「从本仓库源码归档解压后重跑」的结果；复核时逐文件比对过，
  解压出的 56 个文件与本地工程树逐字节一致（0 处差异）。
- PostgreSQL 相关日志里的连接串与口令不出现在本目录，连接参数从环境变量读。
- 全部日志已做本机地址与绝对路径脱敏处理，不含任何真实个人信息、企业信息或凭据。
