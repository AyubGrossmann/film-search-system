"""Проверка корректного завершения приложения."""

import main


def test_main_closes_mysql_and_mongodb(monkeypatch):
    events = []

    class FakeConnection:
        def close(self):
            events.append("mysql_closed")

    monkeypatch.setattr(main, "connect_mysql", lambda: FakeConnection())
    monkeypatch.setattr(main, "connect_mongodb", lambda: None)
    monkeypatch.setattr(main, "show_menu", lambda: None)
    monkeypatch.setattr("builtins.input", lambda _: "0")
    monkeypatch.setattr(main, "close_mongodb", lambda: events.append("mongo_closed"))

    main.main()

    assert events == ["mysql_closed", "mongo_closed"]
