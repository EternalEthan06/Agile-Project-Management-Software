# US-25 View Team Member Time Summary — 后端说明

## 实现范围

管理员选择一名成员以及日期范围，后端从 `TaskWorkSession` 计算每日工时、总工时和平均每日工时，并返回柱状图数据。前端仍需实现成员选择器、日期选择器以及图表渲染。

本项目没有独立的 Project 模型，所以统计范围是当前应用内该成员的全部工时记录，跨任务和 Sprint 汇总。

## 统计口径

- 日期包含起始日和结束日，使用 Django 当前时区，项目默认 `Asia/Kuala_Lumpur`。
- 平均每日工时 = 范围内总时长 ÷ 所选日历天数，包含周末以及没有记录的日期。
- 例：选择 3 天，分别记录 2、0、4 小时，总工时为 6，平均每日工时为 2。
- 工时归属于记录上的 `user`，不取任务当前负责人。更换负责人或移出 Sprint 团队不会转移历史工时。
- 跨午夜记录按实际覆盖的日期拆分。例如 23:00–次日 01:00，各日统计 1 小时。
- 跨出筛选范围的记录，只统计落在范围内的部分。最终日期次日的 00:00 是不包含的上界。
- 每一天都有数据，无记录为 0。总工时、每日工时、平均值各自在完整计算后四舍五入至两位小数，JSON 使用数字，单位为小时。
- 总工时和平均值使用未四舍五入的原始时长计算，因此可能与已四舍五入的每日数字之和有微小差异。
- 已完成、软删除、移动或重新分配的任务/Sprint，其保留的真实工时记录继续参与历史统计。
- 不使用旧的 `Task.accumulated_hours` 总数推算个人工时；旧总数没有记录人和日期，无法可靠分配。

## 权限与成员选择

两个接口都要求登录，且 `is_staff` 或 `is_superuser` 为真。首次登录修改密码的现有规则仍然生效。

成员列表包含普通成员，包括尚无记录或已停用的成员。管理员账号只有在存在真实工时记录时才出现在列表中，从而保留成员升为管理员后的历史。

## 接口 1：选择成员

```http
GET /time-summary/members/
```

Django 路由名称：`backlog:team_member_time_summary_members`。

返回示例：

```json
{
  "ok": true,
  "members": [
    {"id": 7, "username": "ada", "name": "Ada Lovelace", "is_active": true}
  ]
}
```

`id` 用于第二个接口的 `member_id`；`name` 作为选择器文本。成员列表为空时返回 `[]`。

## 接口 2：获取统计与柱状图数据

```http
GET /time-summary/?member_id=7&start_date=2026-10-01&end_date=2026-10-03
```

Django 路由名称：`backlog:team_member_time_summary`。

三个参数均必填；`member_id` 为正整数，日期格式为 `YYYY-MM-DD`，结束日期不能早于开始日期。日期极值若不能转换为有效的时区边界，会返回 400。

返回示例（成员确实记录了 2、0、4 小时时）：

```json
{
  "ok": true,
  "member": {"id": 7, "username": "ada", "name": "Ada Lovelace", "is_active": true},
  "start_date": "2026-10-01",
  "end_date": "2026-10-03",
  "timezone": "Asia/Kuala_Lumpur",
  "days_in_range": 3,
  "average_basis": "calendar_days",
  "has_entries": true,
  "total_hours": 6.0,
  "average_daily_hours": 2.0,
  "daily_time": [
    {"date": "2026-10-01", "hours": 2.0},
    {"date": "2026-10-02", "hours": 0.0},
    {"date": "2026-10-03", "hours": 4.0}
  ],
  "chart": {
    "type": "bar",
    "unit": "hours",
    "labels": ["2026-10-01", "2026-10-02", "2026-10-03"],
    "values": [2.0, 0.0, 4.0]
  }
}
```

前端将 `chart.labels` 作为横轴日期，`chart.values` 作为柱高，`average_daily_hours` 显示在平均工时区域。选择另一名成员或修改日期后重新调用接口即可。

没有记录时仍返回 200，`has_entries` 为 `false`，总数、平均值以及所有每日数字为 0。

## 错误响应

| 情况 | HTTP 状态 | 行为 |
| --- | --- | --- |
| 未登录 | 302 | 跳转至现有登录页 |
| 尚未修改初始密码 | 302 | 跳转至现有修改密码页 |
| 普通成员访问 | 403 | JSON 权限错误 |
| 参数缺失、日期无效、日期倒序 | 400 | JSON 字段错误 |
| 成员不存在或不在可选列表 | 404 | JSON `member_id` 错误 |
| 已登录用户使用非 GET 请求 | 405 | 方法不允许；现有密码中间件和 CSRF 规则仍适用 |

JSON 错误示例：

```json
{"ok": false, "errors": {"end_date": ["End date must be on or after start date."]}}
```

成功与 JSON 错误响应均设置 `no-store`，避免缓存个人工时数据。

## 文件与职责

| 文件 | 变更 | 职责 |
| --- | --- | --- |
| `backlog/forms.py` | 新增 `TeamMemberTimeSummaryForm` | 验证成员编号和日期范围 |
| `backlog/time_summary.py` | 新建 | 成员选择、日期切分、时长汇总和图表数据 |
| `backlog/time_summary_views.py` | 新建 | 登录/管理员检查、只读 JSON 接口和错误处理 |
| `backlog/urls.py` | 添加两条路由 | 将请求连接到新接口 |
| `backlog/tests/test_us25_time_summary.py` | 新建 | 权限、统计边界、真实记录/编辑接口集成测试 |
| `docs/US25_time_summary_backend.md` | 新建 | 统计口径、接口契约和验证说明 |

## 查询与性能

统计服务使用一次按 `user` 和时间交集过滤的查询，只读取开始与结束时间。沿用已有的 `(user, started_at)` 索引，通过迭代读取记录，避免为每一天单独查询。

设日期数为 D、匹配记录数为 N、所有记录覆盖的日期片段总数为 S，计算复杂度为 O(D + N + S)，每日数据占 O(D) 内存。现有记录接口禁止同一成员的时间段重叠，通常 S 随 N 和 D 线性增长。较长日期范围会产生较大的图表响应。

无需新增数据表或迁移。统计查询不写入工时、任务总数或历史记录。

## 验证

在独立的 SQLite 内存测试数据库运行，未使用团队共享数据库。

```powershell
$env:DATABASE_URL = ''
& .\.venv\Scripts\python.exe manage.py test backlog.tests.test_us25_time_summary --verbosity 2
& .\.venv\Scripts\python.exe manage.py check
& .\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

US-25 的 31 项测试通过；Django 系统检查通过；未检测到模型变更。

另外运行了完整测试，并将修改前的 `HEAD` 导出到隔离临时目录进行对照：

| 代码状态 | 运行测试数 | 失败数 | 错误数 |
| --- | --- | --- | --- |
| 修改前的 `HEAD` | 234 | 113 | 41 |
| 加入 US-25 后 | 265 | 113 | 41 |

因此不能声称整个项目测试全部通过。完整测试的失败/错误数量未增加；多项旧测试的账号尚处于必须修改初始密码的状态，请求被重定向到 `/password/change/`，没有执行预期的业务逻辑。US-25 测试设置了已完成密码修改的账号，也另外验证了必须改密码时的重定向行为。

测试覆盖成员选择、未授权访问、初始密码规则、非法参数、无记录、日期首尾、跨午夜/多日切分、当地日期和 UTC 差异、闰日、夏令时、舍入、历史记录、重分配，以及通过 US-19/US-20 原有接口记录和修改工时后重新统计。

这些结果验证后端接口；前端选择器和柱状图尚未实现，也未验证部署后的行为。
