# Changelog 维护指南

本文档说明如何维护项目的 CHANGELOG.md 文件。

## 当前版本：v5.2.0

- 本版新增电池判定规则和自动报告入口，详见 [发布说明](RELEASE_NOTES_v5.2.0.md)。

- v5.1.5 是内部重构与遗留功能退役：校验与 NDAX 扫描收敛为单一权威实现，删除旧验证服务、占位命令、历史 Designer 界面等已断开的功能链；旧内部 Python API 不再保留，二次开发需更新导入。详见 [发布说明](RELEASE_NOTES_v5.1.5.md)、[函数审计](function-audit/README.md) 与 [退役清单](function-audit/retired-features.md)。同版附带一次性的 NDAX 目录选择引导。

- v5.1.4 的全部 9 轮 EXE 精简、72 项现行排除与功能边界见 [完整台账](packaging/windows-exe-slimming.md) 和 [发布说明](RELEASE_NOTES_v5.1.4.md)。annotated tag 正文同时收录完整台账，不只列最后一轮；提交/tag、CI 构建和附件发布的结果须分别核实。

- v5.1.3 的模块整理、图标打包和界面对齐修复见 [发布说明](RELEASE_NOTES_v5.1.3.md)；验证范围与远端构建结果分别记录，不将 tag 推送视为 EXE 验收完成。

- v5.1.2 的操作指南更新与 GitHub Wiki 帮助入口见 [发布说明](RELEASE_NOTES_v5.1.2.md)；版本号变更不代表新 EXE 已构建或发布。

- v5.1.1 的 Windows EXE 启动修复与发布验证见 [发布说明](RELEASE_NOTES_v5.1.1.md)；不要继续分发存在启动问题的 v5.1.0 云端 EXE。
- v5.1.0 的 Viewer 导航恢复、轴刻度区拖动、菜单工具栏验收及派生字段只读详见根目录 [CHANGELOG](../CHANGELOG.md#v510--2026-10-23) 和 [发布说明](RELEASE_NOTES_v5.1.0.md)；v5.0.0 的 NDAX 迁移说明仍适用。

- 软件版本只修改 `src/battery_analysis/_version.py` 的 `__version__`；pyproject 动态版本、包导出、界面兼容封装和构建脚本均读取此值，不另设版本常量。uv 缓存键已包含该文件，执行 `uv run`/`uv sync` 会在版本变化后更新本地包元数据；只用旧环境的 Python、不触发同步可能仍看到旧安装元数据。
- v5.0.0 完整记录在 [发布与迁移说明](RELEASE_NOTES_v5.0.0.md)，根目录 CHANGELOG 保留面向用户的分组摘要。中英文操作指南和文档导航同步更新。
- 本版说明覆盖 v4.1.0 更新提交 `7472e27` 之后的变化，不只覆盖最后一轮补丁；包括主链路迁移、报告/UI 完善、日志审计及配套 CI/网页维护。
- 自动生成器只读取已提交历史，不能发现未提交修复，也不能替代人工编写迁移要求和验证边界。不要用自动生成的简短条目覆盖本版已经核对的详细说明。
- 软件 `5.0.0` 与报告 `4.0/4.1` 等交付编号独立；发布不重置用户报告或 SHA256 成功计次。
- 创建 tag、提交、推送、构建可执行程序和远端发布是独立操作；按实际执行结果记录，不将版本号更新等同于发布完成。

下面的旧版号码为使用示例，不是本项目当前版本。

## 自动生成工具

项目提供了自动化工具 `scripts/generate_changelog.py` 来从 git 提交历史生成 changelog。

### 使用方法

#### 1. 生成从上一个 tag 到 HEAD 的 changelog

```bash
python scripts/generate_changelog.py
```

这会自动：
- 查找最近的 git tag
- 提取从该 tag 到 HEAD 的所有提交
- 按类型分类并生成 markdown
- 更新 CHANGELOG.md 文件

#### 2. 生成指定范围的 changelog

```bash
# 从 v2.8.0 到 v2.8.1
python scripts/generate_changelog.py --from-tag v2.8.0 --to-tag v2.8.1

# 从 v2.8.1 到 HEAD
python scripts/generate_changelog.py --from-tag v2.8.1
```

#### 3. 指定版本号

```bash
python scripts/generate_changelog.py --version v2.9.0
```

#### 4. 只预览不更新文件

```bash
python scripts/generate_changelog.py --output
```

## Commit Message 规范

为了让自动化工具正确分类提交，请遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

### 格式

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### 类型 (type)

- `feat`: 新功能
- `fix`: Bug 修复
- `refactor`: 代码重构
- `perf`: 性能优化
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `test`: 测试相关
- `build`: 构建系统或依赖更新
- `ci`: CI/CD 配置更改
- `chore`: 其他杂项更改

### 示例

```bash
# 新功能
git commit -m "feat: 添加电池温度监控功能"
git commit -m "feat(ui): 添加深色主题支持"

# Bug 修复
git commit -m "fix: 修复文件路径解析错误"
git commit -m "fix(config): 修复配置文件加载失败的问题"

# 重构
git commit -m "refactor: 优化数据处理性能"
git commit -m "refactor(core): 重构服务容器架构"

# 文档
git commit -m "docs: 更新安装指南"

# 构建
git commit -m "build: 升级 PyQt6 到 6.7.0"
```

## 发布流程

### 1. 准备发布

```bash
# 1. 确保所有更改已提交
git status

# 2. 生成 changelog
python scripts/generate_changelog.py --version v2.9.0

# 3. 检查生成的 changelog
git diff CHANGELOG.md

# 4. 更新版本号（src/battery_analysis/_version.py）
# 手动编辑或使用工具

# 5. 提交 changelog 和版本号更新
git add CHANGELOG.md src/battery_analysis/_version.py
git commit -m "chore: 准备发布 v2.9.0"
```

### 2. 创建 tag

```bash
# 创建带注释的 tag
git tag -a v2.9.0 -m "Release v2.9.0"

# 推送 tag
git push origin v2.9.0
```

### 3. 创建 GitHub Release

在 GitHub 上创建 Release 时，可以直接复制 CHANGELOG.md 中对应版本的内容作为 Release Notes。

## 手动维护

如果某些更改需要手动添加到 changelog（例如合并了不符合规范的提交），可以直接编辑 CHANGELOG.md：

1. 在文件顶部找到对应版本
2. 在相应的分类下添加条目
3. 使用 `- ` 开头的列表格式

## 最佳实践

1. **每次发布前生成 changelog** - 确保所有更改都被记录
2. **遵循 commit 规范** - 让自动化工具能正确分类
3. **定期更新** - 不要等到发布时才生成，可以在开发过程中定期更新
4. **人工审查** - 自动生成后检查内容，必要时手动调整
5. **保持简洁** - changelog 应该面向用户，不需要包含所有技术细节

## 工具集成

### Pre-commit Hook

可以添加 pre-commit hook 来检查 commit message 格式：

```bash
# .git/hooks/commit-msg
#!/bin/bash
commit_msg=$(cat "$1")
pattern="^(feat|fix|docs|style|refactor|perf|test|build|ci|chore)(\(.+\))?: .+"

if ! echo "$commit_msg" | grep -qE "$pattern"; then
    echo "Error: Commit message does not follow Conventional Commits format"
    echo "Format: <type>(<scope>): <description>"
    echo "Example: feat(ui): add dark mode support"
    exit 1
fi
```

### CI/CD 集成

可以在 CI/CD 流程中自动检查和生成 changelog：

```yaml
# .github/workflows/release.yml
- name: Generate Changelog
  run: |
    python scripts/generate_changelog.py --version ${{ github.ref_name }}
    git diff --exit-code CHANGELOG.md || echo "Changelog needs update"
```
