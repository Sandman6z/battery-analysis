# 无界面分析与自动化验证

`battery_analysis.cli` 从 JSON 任务文件读取明确的测试信息，无需启动主窗口或点击控件。GUI 后台任务和命令行共用 `pipeline.run_job`，执行输入预检查、NDAX解析、统计、判定、绘图、报告生成及产物内容检查。

## 执行任务

在项目根目录安装锁定依赖，再修改示例中的目录和测试人员等真实信息：

```powershell
uv sync --all-extras --frozen
uv run python -m battery_analysis.cli examples/analysis-job.json
```

示例是 CP361730、单体、卷绕式、300mAh、23℃、无老化的任务。它需要实际 NDAX 文件；示例不会附带或伪造生产测量数据。厂家、地点、人员字段中的 `REPLACE_WITH_ACTUAL_...` 是待替换的占位文本。

一次可传入多个任务，按顺序执行；其中一个失败后仍会报告后续任务的结果：

```powershell
uv run python -m battery_analysis.cli job-a.json job-b.json > batch-result.jsonl
```

`input_path`、`output_path` 和可选的 `test_info.test_profile` 相对路径均相对于各自 JSON 文件所在目录解析。输出目录不能是输入目录或其子目录。文件名相关字段不能包含路径分隔符等非法字符。

标准输出每个任务一行 JSON；日志和第三方解析输出写入标准错误。进程退出码为：全部执行完成返回 `0`，任务输入或执行错误返回 `1`，发生超时返回 `124`。`0` 表示报告生成与检查完成，**不等于电池合格**；批量处理应同时检查每行的 `status` 和 `qualification`。

## 参数来源和校验

| 参数 | 要求 |
|---|---|
| `battery_type` | 显式选择 `Coin Cell` 或 `Pouch Cell`，不按型号名字猜测 |
| `construction_method` | 软包显式选择 `Spiral Type` 或 `Laminate Type`；纽扣不适用 |
| `specification_type`、`manufacturer`、`specification_method` | 实际型号、厂家和连接方式，不从用户桌面配置读取 |
| `datasheet_nominal_capacity` | 用户提供的规格书容量，正整数mAh；后台自动派生分析容量 |
| 分析容量策略 | Coin为600mAh时固定用550mAh（用户确认的经验口径）；其他Coin及全部Pouch直接使用规格书容量 |
| `temperature_value` | 必须明确数值，例如 `Room Temperature:23`、`Room Temperature:0` 或 `Freezer Temperature:-20` |
| `accelerated_aging` | 老化年数，省略时默认0；任务文件应明确填写实际年数，参考容量门槛的适用性单独记录 |
| `requirement_profile` | `Standard` 或软包专用 `Hermes`，不通过型号字符串触发 |
| `standard_version` | 当前支持 `v2.3+supplier-small-pouch`，即v2.3加厂家图片补充的小容量档 |
| `timeout_seconds` | 有限正数；CLI进程边界可中止阻塞中的读取器 |

纽扣电池的 `Standard` 当前表示v2.3中的CR2450测试方案，不能据此宣称覆盖其他所有纽扣规格；型号名称本身不会触发或证明该方案适用。

无需填写`calculation_nominal_capacity`或`capacity_basis`。旧任务中的这两个字段仅兼容读取，不能覆盖固定派生策略。

不要填写百分比或手动构造 `required_usable_capacity`。后台根据明确类型、容量、构造方式和测试方案重新生成判定格。可省略 `current_levels`、`voltage_levels`、`samples_qty`：电流从每个 NDAX 的 `Step.xml` 读取，默认截止电压使用相应规范六档（Hermes七档），样本数从实际文件数量确定。显式提供这些字段时会核对一致性。

每个输入 NDAX 都检查脉冲配方和 `TestInfo.xml` 温度类别；同一任务不能混入不同配方或温度类别。配方中的温度类别不能代替实际环境温度，实际数值仍需在任务中明确填写。可选的外部测试配方 `test_profile` 存在时，也必须与NDAX配方一致。

`anomaly_policy` 默认为 `reject`，遇到需要人工复核的数据问题就终止该任务，不等待弹窗。显式选 `report_incomplete` 可生成标注缺失数据的报告，但不能把缺失的必需判定格变成Pass。明显的实测不合格仍按判据报告。

## 输出和判定状态

成功任务发布到 `output_path/run-<任务指纹前16位>-v<版本>/`。该目录包含：

- `job-result.json`：执行状态、资格判定、适用性说明、输入SHA256、规范版本、容量口径、原始和解析后的测试信息；
- 一份Word报告；
- 日期及版本命名的结果子目录，包含结果与样本两份Excel、测量JSON、CSV、绘图元数据，以及PNG/SVG图表。

`qualification` 使用 `Pass`、`Fail`、`Incomplete`、`NotApplicable`。非参考温度或老化工况可生成统计报告，但不套用文档仅规定于参考温度、无老化条件的容量门槛；此时应读取 `qualification_applicable` 和 `applicability_reason`。

`reference_judgment_cells` 记录该方案的参考判定格；只有工况适用时，`judgment_cells` 才记录本次实际使用的合格判定格。自动消费结果时，不要把参考门槛当作非适用工况的Pass/Fail依据。

只有报告内容检查通过才发布整个结果包。检查包括Excel工作表和结论、Word型号与结论、JSON型号与样本数、PNG可解码性和SVG结构等。相同输入和任务快照的重复执行会被拒绝，不覆盖已有结果；改变明确的报告版本可产生另一个任务结果。

执行中使用该调用专属的 `.analysis-<run_id>` 暂存目录；失败或超时仅清理本次目录。超时发生在原子发布完成之后的极短窗口时，CLI会通过匹配 `run_id` 的结果记录恢复已经完成的输出，不把完整包误删。

## 自动化测试的边界

```powershell
uv run pytest tests/battery_analysis/e2e/test_headless_pipeline.py tests/battery_analysis/e2e/test_headless_cli.py -q
```

这些测试使用 `tests/fixtures/synthetic_ndax.py` 生成的**合成二进制NDAX**，由真实NewareNDA解析器读取，不是只有 `Step.xml` 的空ZIP，也没有mock正常链路的解析、统计、绘图或Word/Excel生成。

测试覆盖真实报告产出、CLI子进程与JSON协议、坏文件、缺必需脉冲、显式容量口径、超时、重复任务拒绝、输出验证失败后的清理，以及已有结果逐文件SHA256不变。失败注入用例仅在故意制造输出失败时替换验证函数。

这证明合成二进制可走通真实软件链路，**不代表已经通过生产NDAX样本验收，也不代表已验证测试设备执行了完整的恒流时长、脉冲时间、温度或抽样程序**。当前可访问的仓库样本只有配方ZIP；生产数据验收需要另行使用真实采样文件，不能以合成数据代替。

CI将这两个测试文件放在独立 `headless-e2e` 作业运行，主测试作业忽略这两份文件，避免重复生成报告。该作业始终上传测试日志、JUnit和临时报告目录，便于核查失败产物；发布作业同时依赖常规测试与该无界面测试。


## 真实数据重构回归（2026-12-14）

同参数回放BatteryR中的73个真实NDAX（9、32、16、16样本四组），与统一容量档位前的产物对比：常温CR2450两组Pass、3500mAh卷绕软包Pass、冷冻CR2450 Fail，结论及统计值全部一致。4份Word、8份Excel内容、测量JSON/CSV及PNG一致；SVG排除生成时间和随机ID后内容一致。原始NDAX的SHA256复核一致。唯一规则内容差异是3500mAh档位来源细化为§7.1.1.9-.10。

常温任务沿用历史回放的23℃假设，不代表确认设备实际温度；<500mAh仍未有真实样本。此回归验证分析与报告重构的一致性，不代表新增完整配方或时序验证。
