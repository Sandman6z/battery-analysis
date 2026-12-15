"""配置对话框共享常量（Rules 表格列定义）"""

RULE_COLUMNS = [
    "Model",
    "Spec Method",
    "Datasheet Capacity\n(mAh)",
    "Requirement Scheme",
]

# Rules 表格中 Spec Method 列的下拉框（可选项来自 battery.specificationMethods）
SPEC_METHOD_COL = RULE_COLUMNS.index("Spec Method")
