from dataclasses import dataclass


@dataclass
class TVConfig:
    serial: str = "192.168.1.104:5555"
    adb_path: str = "adb"


@dataclass
class Config:
    tv: TVConfig = None

    def __post_init__(self):
        if self.tv is None:
            self.tv = TVConfig()


config = Config()
