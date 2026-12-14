"""规则字段读取与电池类型序列化；类型归属由 Rules 显式配置。"""

from battery_analysis.utils.constants import BATTERY_TYPE_BASE


def battery_type_code(battery_type: str) -> str:
    """Serialize the submitted UI/TestInfo type; never guess it from a model name."""
    normalized = "".join(str(battery_type).split()).casefold()
    for code in BATTERY_TYPE_BASE:
        if code.casefold() == normalized:
            return code
    raise ValueError(f"Unknown battery type: {battery_type!r}; select a valid Battery Type")


def extract_spec_name(rule: str) -> str:
    """从规则字符串中提取规格型号名（rule 分段第 0 段）"""
    parts = rule.split("/")
    return parts[0].strip() if parts else ""


def extract_capacity(rule: str) -> int:
    """从规则字符串中提取容量（rule 分段第 2 段）"""
    parts = rule.split("/")
    if len(parts) >= 3:
        try:
            return int(parts[2])
        except ValueError:
            return 0
    return 0


def derive_specifications(rules: list) -> dict:
    """从 rules 列表自动派生 specifications 字典

    返回: {"Coin Cell": [...], "Pouch Cell": [...]}，去重、保持首次出现顺序
    """
    from battery_analysis.utils.battery_type_manager import BatteryTypeManager
    return BatteryTypeManager(rules).specifications()
