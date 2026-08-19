"""Безопасная диагностика MongoDB без INSERT/UPDATE/DELETE."""

from config import MONGO_COLLECTION, MONGO_DATABASE, MONGODB_URL_READ, MONGODB_URL_WRITE
from mongodb_connector import (
    _create_client,
    _get_authenticated_roles,
    _resolve_database_from_write_user,
)


def main():
    read = write = None
    try:
        read = _create_client(MONGODB_URL_READ)
        read.admin.command("ping")
        print("✅ MongoDB READ: подключение успешно")
        print(f"   READ roles: {_get_authenticated_roles(read)}")

        write = _create_client(MONGODB_URL_WRITE)
        write.admin.command("ping")
        print("✅ MongoDB WRITE: подключение успешно")
        print(f"   WRITE roles: {_get_authenticated_roles(write)}")

        target = MONGO_DATABASE or _resolve_database_from_write_user(write)
        print(f"📁 Целевая БД: {target}")
        print(f"📦 Коллекция: {MONGO_COLLECTION}")

        # Только ping: никаких изменений в БД не выполняется.
        write[target].command("ping")
        print("✅ WRITE-доступ к выбранной БД подтверждён на уровне подключения.")
        print("ℹ️ Реальное право INSERT окончательно проверяется самим приложением при сохранении поиска.")
    except Exception as error:
        print(f"❌ Диагностика MongoDB завершилась ошибкой: {error}")
    finally:
        if read is not None:
            read.close()
        if write is not None:
            write.close()


if __name__ == "__main__":
    main()
