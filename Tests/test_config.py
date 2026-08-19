"""Проверка структуры конфигурации без реальных паролей."""

import config


def test_mysql_config_has_expected_keys():
    assert set(config.MYSQL_CONFIG) == {"host", "user", "password", "database"}
    assert config.MYSQL_CONFIG["database"] == "sakila"


def test_mongodb_config_is_defined():
    assert isinstance(config.MONGODB_URL_READ, str)
    assert isinstance(config.MONGODB_URL_WRITE, str)
    assert config.MONGO_DATABASE == "ich_edit"
    assert config.MONGO_COLLECTION == "final_project_060326_Ayub_Dzhabrailov"
