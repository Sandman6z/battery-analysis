### v5.3.0

- 在「帮助 → 检查更新」中查询 GitHub Releases。发现更高的正式版本且已有 Windows EXE 时，可打开对应的下载页面。
- 更新结果弹窗提供 Gitee 发布页面，方便在 GitHub 下载不畅时获取最新版。

[发布说明](docs/RELEASE_NOTES_v5.3.0.md)

---

### v5.2.0

- 新增命令行批量报告入口，桌面与命令行共享分析和报告流程。
- 增加厂家补充的低于 500 mAh 软包档位。600 mAh 纽扣电池按 550 mAh 分析，软包按规格书容量分析。
- 配置表格自动换行并限制窗口尺寸，保存前校验容量、重复规则和方案冲突。
- PR #33 的 Windows 构建和无界面端到端检查通过。使用真实 NDAX 分别验证了 9 个 CR2450 样本和 16 个 CP5022121 样本，两组均通过。低于 500 mAh 的档位使用合成数据验证。

[发布说明](docs/RELEASE_NOTES_v5.2.0.md)

---

### v5.1.5

#### 内部重构与遗留功能退役
- 同一业务规则收敛为单一权威实现：后台任务派发统一走 `TaskManager.run_async`；状态栏切换、Word 模板占位符、设备信息读取各保留一份实现，旧入口改为委托；删除初始化步骤中的默认 `can_execute` 冗余覆盖。
- 输入校验收敛到 `InputValidator`：删除界面侧第二套字段规则，Test Profile 保持可选并与运行前免责声明/比对确认流程对齐；Reported By、Version 仍必填；输入/输出路径必须是已存在的目录，普通文件不再被当作有效路径；计算容量/要求可用容量的实时提示与运行前正整数校验一致；共享规格标签不再被后续字段清除错误高亮；纯校验失败时状态栏展示具体字段错误。
- NDAX 文件发现统一为非递归、扩展名不区分大小写、只选实际文件、按通道数字自然排序；转换预览、批量转换、元数据扫描、校验和与分析共用同一实现，以 `.ndax` 结尾的目录不再进入文件列表。
- 退役已断开的功能链：旧 `ValidationService`/`ValidationController`（字段索引、电池分类与输入格式均与当前契约不符）、五个只显示 Ready 的占位命令及其 Presenter、十个无处理器的隐藏菜单动作、历史 Designer UI 与未使用的 `PyQt6UIFramework`、旧 `ResourceManager`、旧通用 Excel 摘要/校验链、旧逐格 `numeric_utils`，以及空壳设置/刷新方法与未使用异常类型；对应构建引用、快捷键、信号连接、服务注册和测试同步清理。
- 附带一次性的 NDAX 目录选择引导：首次启动高亮真实 Open 按钮，说明直接选择原始 NDAX 文件夹即可，关闭后按 QSettings 记忆不再出现，不替换按钮原有动作。
- 新增函数审计工具 `scripts/audit_functions.py` 与 `docs/function-audit/` 梳理记录：全量函数索引、相似候选结论、功能修复记录与退役台账；当前阈值下 165 个源文件、985 个函数，无完全重复函数体。
- 旧内部 Python API（上述类/函数/命令属性/服务名/QAction）不再保留兼容层，二次开发需更新导入；不修改分析算法、容量判定、NDAX 主输入、异常人工确认规则、报告交付版本或历史账本。

#### 验证与边界
- 全量自动回归 **1316 项通过**（随退役同步删除旧测试并新增有效入口回归）；全仓 Ruff 通过；函数索引与源码行号一致性校验通过。
- 隔离设置目录的离屏真实启动冒烟通过（延迟初始化完成且配置菜单启用后退出码 0）；保留 Qt 字体目录缺失与空配置默认电流/电压等级两条既有警告，本版未解决。
- 用户已在本地简单跑通主流程（NDAX 选择→分析→报告），未发现问题；未执行冻结 EXE 构建、人工逐菜单与大数据性能验收，版本号更新不等于已发布新 EXE。详细范围见 [v5.1.5 发布说明](docs/RELEASE_NOTES_v5.1.5.md)。

---

### v5.1.4

#### Windows EXE 精简与完整台账
- 汇总全部 9 轮精简：Pillow AVIF、lxml.objectify、Qt PDF 图片读取插件及 Qt6Pdf.dll、Jinja2、lxml.html 及其自然孤立 optparse、lxml.sax、Matplotlib 15 个示例数据、SQLite、Pandas Styler/MarkupSafe/模板残留。
- 在 [完整台账](docs/packaging/windows-exe-slimming.md) 与 [JSON 清单](docs/packaging/windows-exe-slimming-v5.1.4.json) 中记录全部 72 项现行排除（65 项既有、7 项新增），以及实际退出的 45 个 Python 模块、39 个文件条目、逐轮实测体积、验证与恢复条件。
- 历史同版本候选 EXE 从 84,075,964 减至 73,687,890 字节，净减少 12.35558%；独立重建对照的 620 字节差异单列，不冒充优化收益。v5.1.4 的干净发布构建与云端附件大小另行记录。
- 沿用 onefile、默认 zlib、optimize=1（保留 docstrings），禁用 UPX/strip；完整保留 NumPy DLL、普通 Excel/Word/图表路径、字体、翻译、时区、界面及 Matplotlib 样式。
- 不更改分析算法、报告编号或已有账本；可选库功能裁剪边界与发布验证见 [v5.1.4 发布说明](docs/RELEASE_NOTES_v5.1.4.md)。未提交的界面/翻译改动不混入本版。

---

### v5.1.3 — 2026-10-23

#### 工程整理与修复
- 将分析计算模块迁至 `battery_analysis.analysis`，报告写入模块迁至 `battery_analysis.reports`；领域模型与服务容器扁平化，同步调用、测试与 PyInstaller 隐式导入配置。
- 应用图标统一放入包内 `resources/icons`，补齐 wheel 包数据与冻结程序资源路径；运行时窗口和 EXE 构建复用相同图标。
- 调整 Report Ver. 与 Tester Location 行的左侧对齐，补齐布局及图标路径回归测试。
- 清理本地会议记录、独立路线图前端和空壳目录；设计与计划移至 `docs/specs`、`docs/plans`，同步工程说明及文档导航。
- 软件升级为 5.1.3，属于内部整理与缺陷修复，不新增用户功能，不重置报告编号或已有账本；旧内部 Python 导入路径不再保留，二次开发需更新导入。包含此前未打 tag 的 v5.1.2 文档与帮助入口更新。

#### 验证与边界
- 全量自动回归 **1267 项通过、9 项跳过**；全仓 Ruff 检查通过；Mypy 检查 176 个源文件通过；冻结锁文件同步成功，安装元数据更新为 5.1.3。
- 未在本地重新构建或人工验收 Windows EXE；tag 推送触发远端 CI 构建及冻结程序启动检查，其结果需单独确认。完整说明见 [v5.1.3 发布说明](docs/RELEASE_NOTES_v5.1.3.md)。

---

### v5.1.2 — 2026-10-23

#### 操作指南与帮助入口
- 重写 GitHub Wiki 首页及中英文简明操作页，按选择数据、核对信息、运行、查看结果组织，说明 NDAX 直读、XML 校验、固定输出路径和只读派生字段。
- 补充配置修改位置、报告版本限制、异常分级与人工放行、结果审计、图表手势及独立 NDAX 转换入口；同步详细指南，修正仍可手选输出目录的过时说明。
- Help → User Manual 改为打开 GitHub Wiki；旧 PDF 入口统一复用帮助管理器。浏览器无法打开时显示警告及 Wiki 地址。
- 软件版本升级为 5.1.2，不改变分析算法、报告交付编号或已有账本；完整说明见 [v5.1.2 发布说明](docs/RELEASE_NOTES_v5.1.2.md)。

#### 验证与边界
- 帮助入口、浏览器失败处理、对话框转发及中英文界面相关测试 27 项通过；版本相关测试另见发布说明。Wiki 页面目标与章节链接检查通过，线上 Wiki 已更新。
- 未执行全量回归、EXE 重新打包或冻结程序验收；版本号更新不等于已发布新 EXE。

---

### v5.1.1 — 2026-10-23

#### Windows 冻结程序启动修复
- 移除 Windows 构建中的 `--strip`，禁用 UPX，避免修改 Python/Qt 原生 DLL 后导致启动时无法加载 `python314.dll`。
- 完整收集 `numpy.libs`，补齐依赖扫描漏收的重命名 MSVC DLL，修复 NumPy 原生扩展加载失败。
- CI 在发布前实际运行冻结 EXE 的 `--smoke-test`，仅在主窗口延迟初始化完成后正常退出；启动异常或超时会阻断发布，失败产物保留用于诊断。
- 修复 v5.1.0 云端 EXE 的启动问题；保留原版本 tag，使用 v5.1.1 交付修复。

---

### v5.1.0 — 2026-10-23

#### BatteryChartViewer 交互恢复
- 继续使用 Matplotlib，新增独立窗口与嵌入窗口共用的导航控制器：绘图区左拖双轴平移，横轴/纵轴刻度区域左拖仅平移对应轴。
- 滚轮以鼠标位置为锚缩放；在刻度区域仅缩放对应轴，右键点击恢复加载数据后的初始视野。
- 自定义操作接入 Home/Back/Forward 历史，避免连续缩放产生重复历史项；工具栏 Pan/Zoom 启用时暂停自定义手势，退出模式后恢复。
- 导航时暂停普通及 KDTree 悬停回调（包括延迟回调）；释放、失焦、关闭或重复安装时清理拖动状态、锁和事件连接。
- 横纵轴改为自适应刻度，避免固定 X 刻度扩张配置的初始范围，改善缩放后的读数；过滤及电池显隐切换继续保留当前视野。
- 嵌入数据图补齐导航工具栏，移除重复的画布创建，纠正嵌入接口返回值说明，并同步操作提示。

#### 自动派生字段与操作指南
- 样本数量及 Datasheet/Calculation Nominal Capacity、Required Useable Capacity 改为只读展示；自动扫描/规则更新仍生效，Tab 顺序跳过这些字段并明确数据来源。
- 同步中英文操作指南、文档导航及发布说明；容量需在 Configuration → Rules 中维护，不在主窗口直接编辑。
- 软件版本由 5.0.3 升级为 5.1.0；不迁移绘图库、不增加依赖、不重置报告交付编号或已有账本。完整说明见 [v5.1.0 发布说明](docs/RELEASE_NOTES_v5.1.0.md)。

#### 验证与边界
- 自动回归 1256 项通过；全仓 Ruff 检查通过，Mypy 检查 177 个源文件通过；源码、安装包元数据、界面封装及构建版本均验证为 5.1.0。测试覆盖主图/单轴导航、锚点、历史、互斥、清理、过滤保留视野，以及菜单和工具栏行为。
- 逐项验证 Open/Exit/About、Home/Back/Forward、原生 Pan/框选 Zoom、布局调整/导出参数/重置、参数编辑和 PNG/SVG/PDF 保存；包含 Qt 文件对话框中文路径、取消及写入失败处理。
- Qt 交互验证采用真实离屏画布与 Qt 对话框；Windows 原生文件对话框、高 DPI 桌面外观、冻结 EXE 的实际操作及大数据性能仍需单独验收，不将自动测试通过等同于这些场景已验证。

---

### v5.0.3 — 2026-10-22

#### 构建与测试入口
- 单 EXE 构建统一使用 launcher 入口，保留闪屏先显示、业务模块后导入的启动顺序；继续使用 PyInstaller onefile。
- 构建缺失 EXE、文件操作失败及发布附件上传失败时明确报错；修正 CI 产物路径，失败时保留诊断目录，支持保留构建缓存。
- 统一应用图标及打包资源路径；两个 GUI 入口共用 Qt 日志处理，不直接依赖标准错误流。
- 测试脚本统一从项目根目录运行并传递真实失败退出码；补齐 HTML 报告依赖，Makefile 使用冻结锁文件同步依赖，Ruff/Mypy 配置对齐 Python 3.14。

#### 类型契约与运行时修复
- 声明主窗口控件和管理器属性，使用 Protocol 明确可视化 Mixin 的跨组件依赖；补充缓存、嵌套集合、配置返回值和可空对象的类型。
- 进度对话框使用正确的 Qt 模态枚举；状态栏调用实际存在的菜单管理接口；移除无效 QApplication.update() 调用，防止将纯 QCoreApplication 当作 GUI 应用设置样式。
- 修正 Qt 可空控件访问及关闭事件签名；将 TestInfo 接收的电流、电压元组规范化为列表。
- 未关闭类型检查规则，未通过批量添加 type: ignore 或 cast 消除诊断。

#### 发布与验证
- 软件版本升级为 5.0.3；报告交付编号及已有账本不重置。
- Mypy 检查 176 个源文件通过，原有 676 条错误已消除；全仓 Ruff 检查通过，自动回归 1219 项通过。
- 本地尚未执行完整冻结 EXE 构建、冻结 GUI/多进程回归、真实发布附件上传或性能收益测量；不将源码检查通过等同于这些行为已验证。

---

### v5.0.2 — 2026-10-22

#### 界面与操作层级
- 主窗口默认宽度从 920px 缩至 720px，高度保持不变；保留可滚动配置区。
- Report Ver. 输入框固定为 100px，Reported By 固定为 200px 并靠左排列，不再随窗口拉长；Run 按钮保持右侧。
- UI 现有字号按原单位统一增加 2，涵盖标签、输入、按钮、菜单、表格及状态提示；不改变导出报告的字体。
- Test Profile 的 Open 按钮改为低强调的中性米灰色，保留悬停、按下、焦点及禁用反馈；Input Path 的 Open 按钮仍为蓝色。
- 配置页将 Rules 和 Manufacturers 直接展示在测试数据字典页，去掉重复分组；整理菜单与配置入口。

#### 型号识别
- NDAX 文件名不含已配置型号时，继续从项目目录名识别；型号匹配忽略大小写并跳过空型号。
- 无法识别型号时明确提示文件或项目名称未匹配，不再误称系统没有对应规则；提供手动选择和测试数据字典入口说明。

#### 发布与验证
- 软件版本升级为 5.0.2；报告交付编号及已有账本不重置。
- 全仓 Ruff 检查通过，自动回归 1187 项通过；Windows 原生界面完成紧凑布局检查，补齐离屏测试的系统字体加载。
- 未执行真实大批次 NDAX 压测、外部 Word/Excel 人工验收及所有 DPI 缩放场景的桌面验收。

---

### v5.0.1 — 2026-10-21

#### 项目与任务状态一致性
- 同类型电池修改规格或成组方式时保留构造选择；直接改变类型时清除已知不兼容规格及派生容量，避免界面与分析参数冲突。
- 任务提交时冻结电池信息、档位、文件、Profile 决策及设备配置；成功计次绑定原项目、输出目录和版本，不污染切换后的项目或覆盖运行期间的版本编辑。
- 切换输入项目时，对缺失的型号、厂家及 DC 仅清除未经手工修改的旧自动值；保留手填和未知来源值。空目录遵循相同策略，旧扫描回调不再污染新项目。
- 统一报告版本输入、运行前校验及数字比较规则，接受两段或三段数字，保留输入过程的中间态。

#### 报告、路径与日期
- 统一 Word 文件命名规则和 Excel/Word 日期传递，修复自定义输出目录导致 TD 回退为 00000000；DC 批次码与实测 TD 保持独立含义。
- 修复完整文件名中的 DC 吞入后续 TD/版本字段，保留括号批次码及合法下划线形式。
- 打开报告限定当前输出根并精确匹配数字版本，不再误开相邻版本或其他项目；完成弹窗和自动图表绑定本次实际交付路径，失败或取消不自动打开图表。
- 完善标准项目输入/输出路径识别、独立 NDAX 转换窗口及分片 Record 工作表读取。

#### 图表、转换与界面
- 区分图表尚未加载与真实加载失败，空图显示中性指引；修复菜单成功返回值缺失引发的假告警，真正菜单失败仍可降级显示图表。
- GUI/API 两个 NDAX 转换池共用 75% worker 预算：4 核及以下预留 1 个逻辑核心，更多核心预留 2 个；单核至少 1 worker。实际并发再按待处理文件数及 Windows 61 进程上限裁剪，显式 worker 参数只能降低安全预算。
- 主分析保持串行；worker 预算不是全应用 CPU 硬上限，未限制原生数值库线程，取消仍可能等待已提交任务结束。
- 完善英文界面、菜单、偏好及转换提示；英文模式使用 Qt 文件选择框以跟随应用语言，其外观不同于 Windows 原生对话框。
- 主窗口直接展示分析页面，转换由独立菜单打开；Output Path 移到 Input Path 下方，标签和路径框对齐，两个 Open 按钮对齐并加宽至原来的 1.5 倍。

#### 发布与验证
- 软件版本升级为 5.0.1，报告交付版本及已有账本不重置；CI/发布 Python 统一为项目要求的 3.14。
- 本轮自动回归 1176 项通过，全仓 Ruff 检查通过；未执行真实大批次 NDAX 压测、外部 Word/Excel 人工验收或全部桌面交互验收。
- 型号被清除时关联容量仍按既有规则清除；本版不单独跟踪手填容量来源，不增加多应用实例账本锁或旧数据迁移。

---

### v5.0.0

**NDAX 原生分析与数据质量追溯**。覆盖 v4.1.0 之后的功能改动及真实数据验证后的修复；完整说明见 [v5.0.0 发布与迁移说明](docs/RELEASE_NOTES_v5.0.0.md)。软件版本与报告交付版本独立。

#### 主链路与迁移变化
- 主分析输入由 `2_xlsx` 的 Excel 改为 `1_ndax` 的原始 NDAX；直接在内存构造 Cycle/Step/Record 分析视图，不再要求先转换中间 Excel。独立 NDAX→Excel 导出功能保留。
- 电流档位统一以 NDAX 内嵌 `Step.xml` 为准，检查档位有效性、重复、顺序和批内一致性；不再按文件名/查表替代实际配方。
- 外部 Test Profile 仅用于对照；数量/值不一致需明确确认使用 Step.xml，无 Profile 时提示说明并记录策略确认。
- 输入校验和改为自然排序的 NDAX 文件集合；旧 XLSX 哈希不能直接匹配，首次使用需刷新登记，历史账本不自动清洗。

#### 异常分级与操作体验
- 普通非判定格缺失不再暂停批次；保留 `None`、`No data`、有效样本数、日志和 JSON，完成提示汇总涉及文件/槽位。
- 判定必需格缺失、缺少必需分析档位、可分析阶段的单文件失败仍需人工放行；整批无有效实测时间戳明确失败。配方解析失败/批内档位不一致在预检查直接拒绝。
- 异常对话框限制屏幕尺寸、支持滚动；显示文件、电流和电压、受影响文件及槽位，保留默认停止和两步确认。
- 型号未配置增加可配置倒计时提示；规格方法未识别时默认 `1S1P` 并提示确认，两类提示合并，修复重复弹框。

#### 报告、类型与数据追溯
- 报告支持 Pass / Fail / Incomplete；空统计格展示 `No data (n=0)`，输出有效样本数，避免空数据直接判 Pass 和空容量比例公式报错。
- 完善 2.25V 容差匹配、历史单点判据的最小值条件和回退告警；单样本 σ=0 明确标注；冷冻语境统一，中文叠片/螺旋可识别。
- JSON、Word 和协调路径统一读取提交的 Battery Type；修复误用型号导致 `PouchCell` 被写成 `CoinCell`。输出类型为空或未知明确报错，不默认回退。
- `Info_Plot.json` 保留原异常和文件状态，新增输入快照、容量依据、异常分类/确认状态、必需判定格及逐格样本覆盖率审计。
- 补齐应用日志：预检查、启动、等待/决定、输出路径、异常细节、失败堆栈、清理和交付检查；不弹窗的已检测异常也留痕。

#### 版本管理与交付安全
- 报告版本允许手动指定，须不低于自动基线/已有交付最高版本且未占用；按数字分段比较，`4.01` 与 `4.1` 视为相同，重复检查跨日期生效。
- 修复“手动版本必须等于自动建议值”的过严限制；快照实际使用版本，成功后保留，计次与手动版本独立处理。
- 版本目录和 Word 独占创建、同名拒绝；失败/取消只清理本次新建产物，不覆盖或删除历史报告。
- 日期统一取最早有效实测时间，跨日记录；报告链接/命名一致，不使用文件修改时间替代实测日期。
- 交付物完整性检查通过后才发一次成功信号并增加成功次数；账本写入采用临时文件加原子替换。
- 统一升级软件版本为 `5.0.0`，uv 构建缓存追踪动态版本源，避免源码版本更新后安装包元数据仍显示旧版本。

#### 配套修复与保持不变
- 独立转换的 Record 超 Excel 行上限自动拆为 `Record_2` 等，兼容读取按名称拼接；修复 PyQt6 字体注册和相关枚举用法。
- GUI 测试离屏执行，扩充 Golden、NDAX、版本、输出保护、异常与同源类型测试；修复发布环境/变更范围、Release 重跑和 Gitee tag 同步，维护 roadmap 网页依赖与构建。
- **保持不变**：报告电压超集；现有容量计算、统计及绘图算法；Calculation 容量依据；部分缺样本后的判定口径。未新增插补/外推、寿命估算或 PDF 全面合规认证。

#### 验证与已知边界
- 本轮自动回归 **891 passed**，Ruff 通过。真实 16 文件完整生成报告，普通缺失阻断 0 次，成功信号 1 次。
- 与既有 v4.0 报告对照，`Info_Image.csv` 逐字节一致，29 条原异常保留，新增 54 格覆盖率审计，JSON 类型为 `PouchCell`；不是 PNG/Word 逐字节一致承诺。
- 新 GUI 全部手动路径、全空容量报告、电流偏差真实样本及更大文件内存边界仍待验收；旧报告/账本不自动改写，硬崩溃残留不自动删除。

---

### v4.1.0

#### 新功能
- feat: 对齐 BatteryQualityRequirements_v2.3 的规则与合格判定
- feat: 脉冲电流档位改为查表自动匹配，配置对话框不再展示 Pulse Currents（后台逻辑保留）

#### 修复和改进
- fix: 悬停提示抽出共享的最近点扫描与标注逻辑，KDTree 版真正回退线性扫描（#6/#22）
- fix: 抽出过滤切换共享逻辑并修复 checkbox 漏更新过滤状态（#7）
- fix: checkinput 拆为三段并以数据表驱动字段检查（#20）
- fix: _deferred_init 拆为三阶段子步骤，refresh_texts 改数据表驱动（#15）
- fix: 统一 factories 异常策略，ImportError 单独分类且不放任其它异常穿透（#3/#4）
- fix: 删除 excel 不可达 None 检查、word 日志统一用模块 logger、__init__ 拆出两个辅助方法（#11/#12/#13）
- fix: 修正 window_actions 分节注释并给 hasattr 守卫补日志（#17/#18）
- fix: window_init/window_actions 9 处局部 import 上移模块顶（#16）
- fix: 5 个 visualization 子 Mixin 补 TYPE_CHECKING 声明与 self 标注（#9）
- fix: window_* 日志改用模块级 logger，删除 validation_manager 死 logger（#21）
- fix: ValidationManager 不再接受空 main_window（#19）
- fix: show_config_dialog 恢复下拉框时 getattr 加默认值与日志（#14）
- fix: Excel 报告写入用 try/finally 保证工作簿关闭（#10）
- fix: 移除 viewer_controls 不可达的 ImportError 分支（#5）
- fix: 去重 battery_chart_viewer_wrapper 的 XML 数据定位逻辑（#1/#2）

#### 架构收敛
- refactor: 拆分 validation_manager 为字段/规格/反馈三模块
- refactor: 拆分 main_window 为初始化/文本/动作三模块
- refactor: 拆分 word_report_writer 为页眉内容与总览表两模块
- refactor: 拆分 excel_report_writer 为格式/主表/样本三模块
- refactor: 拆分 interaction_controls 为 6 个子模块
- refactor: 拆分 visualizer_factory 与 config_dialog 为多文件

---

### v3.2.0

#### 性能提升
- perf: 切换为 `--onefile` 模式，exe 体积从 183MB 降至 **78MB**（-57%）
- perf: 优化 PyInstaller 构建脚本

#### 修复和改进
- fix: 修复低温 XML 文件选择后温度 UI 未正确更新的问题
- fix: 移除多余弹窗、修复 Run 按钮状态重置、忽略重复分析请求
- fix: TaskSignals 以 controller（QObject）为 parent，彻底解决 C++ 对象被提前销毁
- fix: thread_end 必须无条件 emit，error/cancel 不再导致 UI 卡在 Running 状态
- fix: TaskSignals lifecycle — setAutoDelete(False) 防止过早 C++ 析构
- fix: 移除 pushButton_Run 和 sigSetVersion 的重复信号连接
- fix: analysis_runner.update_config → config_manager.update_config
- fix: 修复 Main 类瘦身后的初始化顺序和遗留引用
- chore: 移除调试用的日志语句

#### 架构收敛
- refactor: 删除 Main 类版本/数据处理委托方法
- refactor: 删除 Main 类路径选择委托方法
- refactor: 删除 Main 类可视化委托方法
- refactor: 删除 Main 类验证委托方法
- refactor: 删除 Main 类命令执行委托方法
- refactor: 删除 Main 类杂项委托和死代码

#### CI/CD
- ci: Wiki sync 恢复 GH_PAT 认证，改进中文错误提示
- ci: 修复全部 CI/CD workflow 失败
- ci: Gitee sync 改用 pwsh 避免 Windows PowerShell 5.1 的 UTF-8 解析错误

---

### v3.1.1

#### 修复和改进
- fix(security): 移除遗留 `html-inline` 依赖，消除 4 个 minimist Prototype Pollution 漏洞（GHSA-xvch-5gv4-984h、GHSA-vh95-rmgr-6w4m）

#### 架构收敛
- refactor: 删除确认死代码——`ProgressService`、`ServiceContext`/`MultiServiceContext`、`ServiceLocator`、`SaveSettingsCommand` 及 manager/controller 死方法（净删 962 行）

### v3.1.0

#### 破坏性变更
- **移除顶部 toolbar**：菜单栏已有相同功能，工具栏冗余；用户操作入口统一到菜单栏

#### 功能增强
- feat: 主题系统重构，style_manager / theme_manager / QSS 统一 token 化
- feat: 纯代码构建主窗口 UI（新增 `ui_builder.py`），替代 Designer `.ui` 文件

#### 修复和改进
- fix: Pillow 12.0.0→12.3.0, lxml 6.0.2→6.1.2, setuptools 80.9.0→84.0.0, fonttools 4.60.1→4.64.0（修复 ~21 个 Dependabot 安全漏洞）
- fix: 补 numpy DLL 收集 + 修正 hidden import 路径
- fix: PyInstaller 从 `src/` 目录运行，修复依赖追踪失败
- fix: 资源路径统一用 `sys._MEIPASS`，兼容 `--onefile` 和 `--onedir`
- fix: `--onefile` 改 `--onedir` + 资源路径兼容打包模式
- fix: 补 python-calamine hidden import + 清理打包脚本

#### 架构收敛
- refactor: 删除确认死代码——`ProgressService`、`ServiceContext`/`MultiServiceContext`、`ServiceLocator`、`SaveSettingsCommand`（净删 962 行）
- refactor: 删除 `VisualizationManager` / `FileController` / `ValidationController` 中零调用的死方法

### v3.0.0

#### 破破性变更
- **移除 `xlrd` 依赖**：Excel 读取全面迁移 calamine（Rust 引擎），xlsx 读取提速 8.7x
- **移除 `BackgroundWorker`**：并发模型统一到 `TaskRunner` + `TaskManager`
- **移除 `UIBridge` / `AppContext` / `PathContext`**：Manager 收敛直接 `main_window` 访问
- **移除 `eval()` 复数公式编译**：替换为静态公式表，消除代码注入风险
- **移除双事件总线**（`EventBus` + `DomainEventBus`）：均为死代码
- **移除 7 个未注册 `data_commands`** 与 `CommandManager` 查询方法
- **移除 `DataProcessor` 5 个死方法** 与 `orchestrator._execute_parallel`

#### 性能提升
- perf: xlsx 读取迁移 calamine 引擎，大文件读取提速 **8.7x**
- perf: `pulse_matcher` 三重循环改 numpy 广播向量化，提速 **~19x**
- perf: `charge_calculator` while 线性扫描改 `np.searchsorted` 批量定位，提速 **~11,600x**
- perf: `statistics_utils` 逐 cell 统计改 2D numpy 批量归约
- perf: `battery_analysis` 直传 numpy 数组，去除 `.tolist()` 降级
- perf: `data_processor` 绑定方法不可 pickle 假并行改模块级 worker
- perf: `data_loader.csv_read` 流式计数替代 `list()` 全量读，消除内存翻倍
- perf: `cpu_percent` 非阻塞采样 `interval=None`，消除主线程 1 秒阻塞
- perf: `resizeColumnsToContents` 150ms 去抖，降低窗口调整频率
- perf: pandas/matplotlib 移入函数级延迟导入，加速启动路径

#### 功能增强
- feat: 图表嵌入主窗口（`FigureCanvasQTAgg`），假按钮替换为 Qt 控件
- feat: KDTree hover 优化，实时更新
- feat: 报告生成隔离（独立 `Figure` + `FigureCanvasAgg`），脱离全局 pyplot 状态
- feat: `TaskRunner` 协作式取消（`progress_callback` 取消检查点），替代 `QThread.terminate()`
- feat: `TaskSignals` 扩展 `info`/`thread_end`/`rename_path`/`start_visualizer` 4 信号
- feat: 扫描后 Excel 解析、SHA-256 校验和计算移入后台线程，UI 不再冻结

#### 修复和改进
- fix: `QMessageBox.error` 改为 `critical`，修复 PyQt6 不存在的 API
- fix: 电池按钮曲线映射统一为电池主序，修复多电流档切换错电池
- fix: 悬停按过滤按钮 dict 状态选择曲线，修复 All Data 模式悬停仍显示 Filtered
- fix: 报告 Filtered 图改用过滤后数据 `[2]/[3]`，修复与 Unfiltered 图完全相同
- fix: `data_utils` 补 `import logging`，修复 fallback 分支 NameError
- fix: Gitee 同步 token 改用 `http.extraheader`，消除 remote URL 凭据泄漏
- fix: `build.py` 检查 PyInstaller returncode，失败 `sys.exit(1)`，堵住 CI 假绿
- fix: 启动/初始化路径裸 except 记录完整回溯，消除静默吞错
- fix: `data_processor` generation counter 替换启发式 stale guard，堵旧结果接受窗口
- fix: `translator.py` 旧 `eval` 空命名空间无 `int` 的 latent bug

#### 架构收敛
- refactor: 并发模型统一到 `TaskRunner` + `TaskManager`，删除 `BackgroundWorker`
- refactor: `AnalysisWorker` 迁移 `TaskRunner`，5 信号并入 `TaskSignals`
- refactor: 删除 `ServiceContainer.register()` 与 `Services._name_map` 死代码
- refactor: 删除双事件总线、7 个未注册 data_commands、5 个 DataProcessor 死方法
- refactor: 回退 UIBridge，删除 `app_context.py`（149 行）
- refactor: `translator.py` 去 eval，plural 公式表替换动态编译
- refactor: 工具链现代化——ruff 替换 flake8+black、依赖版本修正、mypy 引入

#### CI/CD
- ci: `uv sync --frozen` 锁文件生效，`gh release` 替换 `readFile`，CHANGELOG 集成

### v2.14.0

#### 功能增强
- feat: 电池按钮正序排列，名称分隔符 `_` 改为 `-`

#### 修复和改进
- fix: 主窗口构造时即初始化 logger，避免 `_deferred_init` 前访问崩溃
- fix: 修复电池按钮排序方向与点击串扰
- fix: 修复 FancyBboxPatch pad 过大导致按钮视觉扩张
- fix: 移除 plt_figure 激进窗口操作，修复多显示器 DPI 下控件点击偏移

#### 重构优化
- refactor: 统一版本单一来源，版本号由 `_version.py` 提供

#### 测试
- test: 适配重构后的 API 并修复 Qt pending timer 残留导致套件卡住

### v2.13.0

#### 功能增强
- feat: 新增电池分类器工具，根据电池规格自动推断电池类型
- feat: 配置对话框改为主从结构，规则表支持按行编辑，规格改为派生只读
- feat: 默认语言锁定为英文，重建 en / zh_CN 翻译目录

#### i18n 国际化
- i18n: 将运行时硬编码中文消息全部改为英文 msgid
- i18n: 收紧 msgid 提取正则，新增翻译目录回环测试

#### 重构优化
- refactor: 移除冗余 LanguageHandler，语言切换由主窗口统一处理
- refactor: 移除未集成的 i18n/application/visualizer 服务与 clean-architecture 骨架
- refactor: 配置加载统一经 ConfigService 路由，清除自定义配置路径缓存

#### Bug Fixes
- fix: 构造方法下拉框仅 Pouch Cell 启用并回填，Coin Cell 禁用并清空
- fix: 校验失败字段高亮覆盖所有必填字段（含下拉框、数值框）
- fix: 输入校验失败时逐条列出真实失败字段，不再误报 Reported By
- fix: 首次运行时从规则派生默认电池规格，避免空界面
- fix: 测试前先收集设备，确保派生位置使用最新数据
- fix: 修复状态栏重翻译哨兵，菜单切换语言后重译失效

### v2.12.2 (Released)

#### Bug Fixes
- fix: 静默 openpyxl "Workbook contains no default style" 警告，消除日志噪音
- fix: 解决循环导入——将共享常量拆分为独立 constants.py 模块

#### 重构优化
- refactor: 清理重复代码——strFileCurrentType循环、matplotlib字体、颜色数组
- refactor: 清理冗余代码，总计 -1,911 行

#### 清理
- chore: 删除不再使用的测试文件以清理代码库

### v2.12.1 (Released)

#### Bug Fixes
- fix: Minor bug fixes and stability improvements

### v2.12.0

#### 功能增强
- feat: 实现无边框UI设计，采用暖色调米色配色方案
- feat: 重构初始化管理器和协调器，支持按阶段分组的模块化初始化流程
- feat: 重构路径提供和统计计算模块，优化代码结构和依赖关系
- feat: 添加数据过滤、Excel处理、日期解析和绘图等实用工具函数
- feat: 精简主窗口组件获取方法，移除冗余文档和异常处理
- feat: 添加创建示例XLSX文件功能，供测试使用
- feat: 删除不必要的图标及资源文件，优化样式管理和路径解析

#### 重构优化
- refactor: 优化XlsxWordWriter方法，提高清晰度和功能
- refactor: 重构电池分析测试并添加实用工具函数

#### 修复和改进
- fix: 修正测试用例中的路径引用，确保正确加载图标和语言管理
- fix: 更新CI-CD配置以支持offscreen渲染，优化端到端测试中的QApplication实例管理

#### 构建和CI/CD
- ci: 修复CI-CD流水线，修复测试失败并排除手动测试，升级至Node.js 24
- ci: 修复wiki初始化路径中的git用户配置和secrets引用

### v2.11.0

#### 功能增强
- feat: 根据电池规格自动判定温度类型（280→Freezer/-20°C，380→Room Temperature）
- feat(配置): 新增电池型号 CR2450HE1、CR2450HE4
- feat(配置): 新增测试设备信息 Liba M1（QA）
- feat(配置): 更新制造商 GP&LB 替代 LBA
- feat(配置): 更新 VGFernitz 设备序列号和硬件/固件版本

#### 配置迁移
- fix: 将 setting.ini 配置系统替换为 JSON，移除对旧 INI 文件的运行时依赖
- fix: 更新 preferences_dialog 配置标签页支持 JSON 配置文件
- fix: 更新 config_utils.find_config_file 默认文件名从 setting.ini 改为 config.json
- fix: 在 Event.__init__ 中用 time.time() 替换废弃的 asyncio.get_event_loop()

#### 清理
- chore: 移除已废弃的 setting.ini、构建残留和迁移计划文档
- chore: 移除死代码 get_item()（零调用者）
- chore: 移除 build.py 中已死亡的 CaseSensitiveConfigParser 类
- refactor: 移除 `_initialize_current_and_voltage_levels` 和 `load_user_settings` 死代码

#### 文档
- docs: 更新 README 配置说明为 JSON 配置系统
- docs: 更新 NUITKA_BUILD.md 版本号至 2.10.0

### v2.9.0

#### 功能增强
- feat: 新增图表写入模块(plot writer)，支持电池数据可视化输出
- feat(日志管理器): 添加日志文件删除重试机制以处理文件锁问题

#### 修复和改进
- fix(Excel写入): 优化常规数据列和超链接处理逻辑
- fix(图表标题): 重构标题生成逻辑，使用统一的build_plot_title函数构建图表标题
- fix(图表标题): 添加动态标题支持，通过元数据文件更新图表标题
- fix(图表标题): 简化标题获取过程并添加默认值处理
- fix(环境信息): 确保清空并更新主窗口的环境信息
- fix(服务依赖图): 优化拓扑排序逻辑，增强对循环依赖的检测
- fix(matplotlib): 更新字体配置以支持emoji显示
- fix: 将日志级别从INFO更改为WARNING，减少日志输出
- fix: 改进异常处理和错误提示
- fix: 增强Excel文件解析的健壮性和错误处理

### v2.8.2

#### 功能增强
- feat: 添加Nuitka打包指南和打包脚本，优化打包流程
- feat(配置): 添加配置管理功能并优化UI组件初始化
- feat(battery_chart_viewer): 添加动态调整纵轴范围功能
- feat(缓存): 为FileService和DataProcessor添加缓存机制

#### 修复和改进
- fix(battery_chart_viewer): 优化动态调整Y轴范围和刻度间隔逻辑
- fix(ci): 修复 GitHub Actions 中 secrets.GH_PAT 的条件判断语法

#### 性能优化
- perf(data_processor): 优化DataFrame内存使用以减少内存消耗

#### 重构优化
- refactor: 清理临时测试脚本和过时文档，精简项目结构

#### 构建和CI/CD
- build: 升级版本至2.8.0
- ci(workflow): 改进wiki同步工作流的可靠性和健壮性

#### 文档
- docs: 添加NUITKA_BUILD.md打包指南
- docs: 添加CHANGELOG维护指南
- docs: 精简和整合文档目录，删除历史报告文档

### v2.8.1

#### 修复和改进
- fix(文件写入): 确保输出目录存在，自动创建缺失的目录
- fix(分析工作线程): 确保输出根目录存在，添加目录创建逻辑
- fix(配置): 修复自定义配置路径切换时的缓存同步问题
- fix(配置): 更新电池配置文件，修正规格类型和测试信息

#### 重构优化
- refactor: 日志等级从 info 调整为 debug，优化性能和日志输出

#### 构建和CI/CD
- build: 升级版本至2.8.1

### v2.8.0

#### 功能增强
- feat: 添加自定义配置文件路径功能
- feat(ui): 新增 Specification Type/Method/Manufacturer 等下拉框组件
- feat(i18n): 增强偏好设置对话框的国际化支持
- feat(validation): 增强验证管理器功能

#### 构建和CI/CD
- build: 升级版本至2.8.0

### v2.7.0

#### 功能增强
- feat: 增强配置值解析逻辑并修复路径配置
- feat(多语言支持): 添加语言处理器并更新配置
- feat(配置管理): 为配置文件查找添加缓存选项

#### 重构优化
- refactor(环境适配): 将环境相关方法提取到独立的环境适配器模块
- refactor(信号处理): 将线程状态处理逻辑从主窗口移至信号连接器
- refactor(ui): 将缩放功能移至menu_manager并清理主窗口代码
- refactor(ui_manager): 将用户设置加载功能从主窗口移至UI管理器
- refactor(信号连接): 将信号连接逻辑提取到独立的SignalConnector类
- refactor(progress_dialog): 将进度对话框类移至独立模块并更新配置
- refactor(ui): 将状态栏消息更新和菜单连接逻辑移至menu_manager
- refactor(main_window): 将工具栏和菜单功能委托给menu_manager

#### 修复和改进
- fix: 简化窗口标题生成逻辑，移除国际化支持
- fix: 解决循环导入问题并优化控制器初始化

#### 构建和CI/CD
- build: 升级版本至2.7.0

### v2.6.0

#### 功能增强
- feat: 添加文件验证模块并优化路径管理
- feat(visualization): 增强可视化工具的数据加载和更新检测功能
- feat(配置服务): 为配置文件查找添加缓存选项

#### 重构优化
- refactor: 优化初始化流程并改进模块导入
- refactor(deps): 移除未使用的gitpython依赖
- refactor(config): 在setting.ini中添加配置组命名规范的注释

#### 修复和改进
- fix(battery_analysis): 添加输入参数验证和错误处理
- fix(build): 保留setting.ini原始注释并更新PltConfig配置

#### 构建和CI/CD
- build: 升级版本至2.6.0

### v2.5.0

#### 功能增强
- feat: 实现并行初始化，使用ThreadPoolExecutor优化启动速度
- feat: 移除未使用的依赖，减少打包体积

#### 重构优化
- refactor: 优化代码结构，提高可维护性
- refactor: 改进初始化流程，实现优先级分组和并行执行

#### 构建和CI/CD
- build: 升级版本至2.5.0

### v2.4.1

#### 功能增强
- feat: 优化导入结构，减少启动时的导入时间

#### 重构优化
- refactor: 移除未使用的导入（re, time, matplotlib）
- refactor: 修复UI图标缺失问题，添加resources_rc导入

#### 构建和CI/CD
- build: 禁用UPX压缩以解决构建问题

### v2.4.0

#### 功能增强
- feat: 升级电池分析应用至2.4.0版本并增强日志系统
- feat: 将MD5校验和升级为SHA256以提高安全性

#### 重构优化
- refactor(version_manager): 改进版本管理逻辑，支持SHA256校验和
- refactor: 优化版本计算和更新机制

#### 构建和CI/CD
- ci: 更新CI/CD工作流中的发布信息生成脚本

### v2.3.0

#### 功能增强
- feat(utils): 新增并行处理工具和缓存功能
- feat(应用实例): 实现单例模式防止重复启动应用
- feat(i18n): 增强本地化功能支持显示名称和系统区域检测

#### 重构优化
- refactor(数据分析): 优化数据处理性能并重构组件获取逻辑
- refactor(build): 优化PyInstaller构建配置
- refactor: 优化代码结构和错误处理逻辑
- refactor(utils): 优化变量命名并提取异常检测逻辑
- refactor(数据工具): 重命名变量以符合命名规范

#### 构建和CI/CD
- ci(workflow): 优化CI/CD工作流并改进发布机制
- build: 更新Python版本要求至3.13并优化依赖管理
- fix(build): 更新Python版本至3.13并添加locale目录支持

### v2.2.0
1. 重构版本管理系统，实现中心化版本控制
2. 添加初始化管理器，将主窗口初始化流程重构为模块化步骤
3. 实现命令模式，重构电池分析功能
4. 添加命令管理器和验证管理器
5. 为所有UI控件添加工具提示
6. 将测试配置管理和分析运行逻辑提取到独立管理器类
7. 实现电池测试分析领域核心功能
8. 添加温度处理、路径管理和报告管理功能
9. 按照分层架构重构服务注册和应用服务逻辑
10. 删除过时的架构和UI设计文档，清理代码库
11. 优化代码结构，提高可维护性和模块化程度

### v2.1.4
1. 更新Python版本从3.11到3.13，提升运行性能和兼容性
2. 优化底层依赖管理，确保与Python 3.13兼容
3. 更新项目配置，添加Python 3.12和3.13支持

### v2.1.3
1. 更新版本号至2.1.3
2. 修复报告路径错误问题
3. 优化规格类型匹配逻辑以避免短匹配优先
4. 调整界面布局间距和高度以优化显示效果
5. 将测试者和报告者组合框改为可编辑
6. 优化样式管理并清理冗余代码
7. 添加报告打开功能并优化分析完成提示
8. 修复和新增功能，提升应用稳定性和用户体验

### v2.1.2
1. 更新版本号至2.1.2
2. 优化代码结构和可维护性
3. 完善国际化支持
4. 修复已知bug

### v2.1.1
1. 修复visualizer中图像显示不全的问题（纵坐标从0开始显示）
2. 优化坐标轴配置管理，实现参数可动态调整
3. 修复无XML文件启动时file-open菜单点击无响应的问题
4. 确保无论是否选择XML文件，Open功能始终可用

### v2.1.0
1. 将原来单独的visualizer工具exe功能合并到主UI中，二者合并为同一个exe，减少不必要的空间浪费，也节省了打包时间
2. 优化代码结构，提高可维护性
3. 修复已知bug

### v2.0.0
1. 更新版本号从1.0.1到2.0.0
2. pyqt5 升级到 pyqt6
3. 修复一些 pyqt6 不兼容的问题

### v1.0.1
1. 更新版本号从1.0.0到1.0.1，统一构建版本与GitHub Release版本号

### v1.0.0.29
1. add virtual environment support
2. fix a typo

### v1.0.0.28
1. fix calculate mean +/- (2/3 * )std value issue.

### v1.0.0.27
1. update the accuracy judgment method.

### v1.0.0.26
1. add more colors for drawing graph when the number of current level > 4.
2. add a new sample word file and use it when the number of current level > 4.

### v1.0.0.25
1. rename <u>*sample.docx*</u>, delete "_V1.0".
2. update for large capacity batteries.

### v1.0.0.24
1. Add interface for <u>*RequiredUseableCapacity*</u>.

### v1.0.0.23
1. Update <u>*MD5.csv*</u> as a hidden file.
2. Select the maximum pulse current's <u>*μ -2σ*</u> as the reference value to calculate.

### v1.0.0.22
1. Update <u>*Main_ImageShow.py*</u> and <u>*PltConfig/Title*</u> to adapt different pulse current.
2. Set default test profile as "Not provided".

### v1.0.0.21
1. Automatically fill <u>*lineEdits*</u> after selecting input and output path, analysis version is set by input <u>*.xlsx*</u> checksum and executed times.
2. Update <u>*src/battery_analysis/main/main_window.py*</u> checker.
3. Update <u>*src/battery_analysis/main/main_window.py*</u> and <u>*src/battery_analysis/ui/ui_main_window.py*</u>.
4. Update directory structure and rename <u>*Report.docx*</u>'s name.

### v1.0.0.20
1. Fix version bug in  *\__build__.py*.

### v1.0.0.19
1. Format code.
2. Update *\__build__.py*, add version infomation to *<u>BatteryTest-DataConverter.exe</u>*, so that it won't get version from *<u>setting.in</u>i* any more.
3. *<u>lineEdit_Temperature</u>* can input letter now.
4. In <u>*Sample.xlsx*</u>, if test is pass, <u>*Remarks*</u> shows "OK" instead of "Take as reference".
5. <u>*Report.docx*</u> add version number.

### v1.0.0.18
1. Set a threshold when check pulse current because the <u>*.xlsx*</u> data files may have non-standard pulse current.
2. Update *\__build__.py* a function that build a test version application.

### v1.0.0.17
1. Automatically save <u>*tableWidget_TestInformation*</u> without <u>*Enter*</u> when click <u>*Run*</u>.
2. If <u>*strTestInformation*</u> is "", don't save the section to avoid generate <u>*[General]*</u> senction in <u>*setting.ini*</u>.

### v1.0.0.16
​	fix the bug that write <u>*\u2103(℃)*</u> to <u>*.docx*</u> report file lead to an unexpected <u>*space_after*</u>, so add <u>*℃*</u> to sample <u>*.docx*</u> report file and don't write it anymore.

### v1.0.0.15
1. <u>*.ini*</u> file add test information of different tester location, automatically set <u>*tableWidget_TestInformation*</u> when choose <u>*comboBox_TesterLocation*</u>.
2. fix some bugs and update format of <u>*.docx*</u> report file.

### v1.0.0.14
​	fix the bug that <u>*.docx*</u> report file has a wrong actual measured minimum capacity percentage.

### v1.0.0.13
​	fix the bug which convert <u>*CP224642A*</u> to <u>*CP224642*</u>, but we need <u>*CP224642A*</u>.

### v1.0.0.12
​	fix the bug that <u>*src/battery_analysis/main/main_window.py*</u> raise an unexpected exception.

### v1.0.0.11
​	fix *\__build__.py* bug.

### v1.0.0.10
1. Add <u>*.docx*</u> report file.
2. Refactor the <u>*src/battery_analysis/utils/battery_analysis.py*</u>, <u>*src/battery_analysis/utils/exception_type.py*</u>, <u>*src/battery_analysis/utils/file_writer.py*</u>, <u>*src/battery_analysis/utils/version.py*</u> code.
3. Update GUI.

### v1.0.0.9
​	Add <u>*.json*</u> file.

### v1.0.0.8
​	Add <u>*.svg*</u> image.

### v1.0.0.7
​	<u>*plt_ (un)FilteredLoadVoltageOverCharge*</u>'s title name: pouch cell is @<u>*2.0mA*</u>.

### v1.0.0.6
​	Update <u>*(un)FilteredLoadVoltageOverCharge.png*</u> and <u>*plt_ (un)FilteredLoadVoltageOverCharge*</u>.

### v1.0.0.5
1. Update the default saved <u>*.png*</u> name in the PLT program.
2. Coin cell add cut-off voltage **2.4V**.
3. Update <u>*Sample.xlsx*</u>.

### v1.0.0.4
​	Update *\__build__.py*.

### v1.0.0.3
1. Add new battery type: *<u>CP224642(-920@2mA)</u>*
2. Pouch cell's <u>*Datasheet Nominal Capacity*</u> and <u>*Calculation Nominal Capacity*</u> set to **920mAh**, and its *<u>Required Useable Capacity</u>* is **80%** * <u>*Calculation Nominal Capacity*</u>.
3. Pouch cell add cut-off voltage **2.4V**.
4. Update <u>*Sample.xlsx*</u>, <u>*Result.xlsx*</u> and <u>*Result.csv*</u>.
5. Create *<u>.png</u>* instead of *<u>.svg</u>*.
6. Automatically set the *<u>Specification Type</u>* according to the <u>*Battery Type*</u>.

### v1.0.0.2
​	Update graph line name in <u>*BatteryTest-ImageMaker.exe*</u>.

### v1.0.0.1
​	lineEdit_BatchDateCode can input letters.

### v1.0.0.0
​	First release.