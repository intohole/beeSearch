"""
配置管理模块
支持JSON和YAML格式的配置文件
"""
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path

# 尝试导入YAML支持
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认路径
        """
        self.config_path = config_path or self._find_config_file()
        self.config: Dict[str, Any] = {}
        self.load_config()
    
    def _find_config_file(self) -> str:
        """
        查找配置文件
        优先级：config.yaml > config.yml > config.json
        """
        # 首先检查当前工作目录
        current_dir = Path.cwd()
        
        # 检查YAML文件
        if YAML_AVAILABLE:
            yaml_path = current_dir / "config.yaml"
            if yaml_path.exists():
                return str(yaml_path)
            
            yml_path = current_dir / "config.yml"
            if yml_path.exists():
                return str(yml_path)
        
        # 检查JSON文件
        json_path = current_dir / "config.json"
        if json_path.exists():
            return str(json_path)
        
        # 如果当前目录没有，检查项目根目录
        base_dir = Path(__file__).parent.parent
        
        # 检查YAML文件
        if YAML_AVAILABLE:
            yaml_path = base_dir / "config.yaml"
            if yaml_path.exists():
                return str(yaml_path)
            
            yml_path = base_dir / "config.yml"
            if yml_path.exists():
                return str(yml_path)
        
        # 检查JSON文件
        json_path = base_dir / "config.json"
        if json_path.exists():
            return str(json_path)
        
        # 默认返回当前目录的JSON路径
        return str(current_dir / "config.json")
    
    def load_config(self) -> None:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            # 如果配置文件不存在，创建默认配置
            self.config = self._get_default_config()
            self.save_config()
            return
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                if self.config_path.endswith(('.yaml', '.yml')):
                    if YAML_AVAILABLE:
                        self.config = yaml.safe_load(f)
                    else:
                        raise ImportError("PyYAML未安装，无法加载YAML配置文件")
                else:
                    self.config = json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}，使用默认配置")
            self.config = self._get_default_config()
    
    def save_config(self) -> None:
        """保存配置到文件"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                if self.config_path.endswith(('.yaml', '.yml')):
                    if YAML_AVAILABLE:
                        yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
                    else:
                        raise ImportError("PyYAML未安装，无法保存YAML配置文件")
                else:
                    json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "app": {
                "name": "BeeSearch",
                "version": "1.0.0",
                "debug": False,
                "host": "0.0.0.0",
                "port": 8000,
                "reload": False
            },
            "search": {
                "index_dir": "indexdir",
                "write_batch_size": 100,
                "max_results": 1000,
                "default_per_page": 10,
                "max_per_page": 100
            },
            "analyzer": {
                "type": "remote",  # remote 或 local
                "remote_service": {
                    "base_url": "http://127.0.0.1:8000",
                    "timeout": 30,
                    "max_retries": 3,
                    "retry_delay": 1.0
                },
                "fallback": {
                    "type": "local",
                    "use_jieba": True,
                    "use_stop_words": True
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "file": {
                    "enabled": False,
                    "path": "logs/app.log",
                    "max_size": "10MB",
                    "backup_count": 5
                }
            },
            "cors": {
                "enabled": True,
                "allow_origins": ["*"],
                "allow_credentials": True,
                "allow_methods": ["*"],
                "allow_headers": ["*"]
            }
        }
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置值，支持点分隔的路径
        
        Args:
            key_path: 配置键路径，如 "app.port"
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def set(self, key_path: str, value: Any) -> None:
        """
        设置配置值，支持点分隔的路径
        
        Args:
            key_path: 配置键路径，如 "app.port"
            value: 配置值
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def update(self, updates: Dict[str, Any]) -> None:
        """
        批量更新配置
        
        Args:
            updates: 更新的配置字典
        """
        self._deep_update(self.config, updates)
    
    def _deep_update(self, base_dict: Dict[str, Any], update_dict: Dict[str, Any]) -> None:
        """深度更新字典"""
        for key, value in update_dict.items():
            if key in base_dict and isinstance(base_dict[key], dict) and isinstance(value, dict):
                self._deep_update(base_dict[key], value)
            else:
                base_dict[key] = value


# 创建全局配置管理器实例
config = ConfigManager()


def get_config() -> ConfigManager:
    """获取全局配置管理器实例"""
    return config