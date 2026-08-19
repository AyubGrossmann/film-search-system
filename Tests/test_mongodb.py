"""Тесты логики MongoDB без реального подключения к серверу."""

from datetime import datetime

import mongodb_connector


class FakeCollection:
    def __init__(self):
        self.inserted = []
        self.pipelines = []

    def insert_one(self, document):
        self.inserted.append(document)

    def aggregate(self, pipeline):
        self.pipelines.append(pipeline)
        return []


class FakeDatabase:
    def __init__(self):
        self.collection = FakeCollection()

    def __getitem__(self, name):
        assert name == mongodb_connector.MONGO_COLLECTION
        return self.collection


def test_save_search_writes_expected_document():
    db = FakeDatabase()
    class FakeWriteCollection:
        def insert_one(self, document):
            db.collection.inserted.append(document)

    class FakeWriteDb:
        def __getitem__(self, name):
            return FakeWriteCollection()

    class FakeWriteClient:
        def __getitem__(self, name):
            return FakeWriteDb()

    mongodb_connector._write_client = FakeWriteClient()
    mongodb_connector._target_database = "ich_edit"
    try:
        assert mongodb_connector.save_search(
            db, "keyword", {"keyword": "matrix"}, 7
        ) is True
    finally:
        mongodb_connector._write_client = None
        mongodb_connector._target_database = None

    document = db.collection.inserted[0]
    assert document["search_type"] == "keyword"
    assert document["params"] == {"keyword": "matrix"}
    assert document["results_count"] == 7
    assert isinstance(document["timestamp"], datetime)


def test_popular_pipeline_uses_latest_document_before_grouping():
    db = FakeDatabase()
    mongodb_connector.show_popular_queries(db)

    pipeline = db.collection.pipelines[0]
    assert pipeline[0]["$match"]["search_type"]["$in"] == ["keyword", "genre__years_range"]
    assert pipeline[1] == {"$sort": {"timestamp": -1}}
    assert pipeline[2]["$group"]["frequency"] == {"$sum": 1}
    assert pipeline[2]["$group"]["results_count"] == {"$first": "$results_count"}
    assert pipeline[-1] == {"$limit": 5}


def test_recent_unique_pipeline_groups_after_sorting():
    db = FakeDatabase()
    mongodb_connector.show_recent_unique_queries(db)

    pipeline = db.collection.pipelines[0]
    assert pipeline[0]["$match"]["search_type"]["$in"] == ["keyword", "genre__years_range"]
    assert pipeline[1] == {"$sort": {"timestamp": -1}}
    assert pipeline[2]["$group"]["timestamp"] == {"$first": "$timestamp"}
    assert pipeline[3] == {"$sort": {"timestamp": -1}}
    assert pipeline[-1] == {"$limit": 5}


def test_print_query_list_handles_missing_optional_fields(capsys):
    mongodb_connector.print_query_list([{"_id": {}}], popular=True)
    output = capsys.readouterr().out
    assert "Тип: -" in output
    assert "Частота: 0" in output
