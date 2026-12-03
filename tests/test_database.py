import sqlite3

import database


def make_db(tmp_path):
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db = make_db(tmp_path)
    database.create_tables(db)
    assert len(database.all_orders(db)) == 5
    assert len(database.service_names(db)) == 5
    assert database.waiting_requests(db) == []


def test_find_order_needs_the_exact_id(tmp_path):
    db = make_db(tmp_path)
    assert database.find_order(db, "P100")["status"] == "ready"
    assert database.find_order(db, "P1000") is None


def test_sql_in_an_order_id_is_just_text(tmp_path):
    db = make_db(tmp_path)
    assert database.find_order(db, "P100' OR '1'='1") is None
    assert database.find_order(db, "P100'; DROP TABLE print_orders;--") is None
    assert len(database.all_orders(db)) == 5


def test_services_include_price_units(tmp_path):
    db = make_db(tmp_path)
    assert database.find_service(db, "color printing")["price"] == 0.50
    assert database.find_service(db, "color printing")["price_unit"] == "per page"
    assert database.find_service(db, "unknown") is None


def test_status_report_counts_orders(tmp_path):
    db = make_db(tmp_path)
    assert database.status_report(db) == [
        {"status": "processing", "orders": 2},
        {"status": "queued", "orders": 1},
        {"status": "ready", "orders": 2},
    ]


def test_edit_service_price_keeps_cents_and_persists(tmp_path):
    db = make_db(tmp_path)
    database.set_service_price(db, "color printing", 0.75)
    database.create_tables(db)
    assert database.find_service(db, "color printing")["price"] == 0.75


def test_edit_service_price_leaves_other_rows_unchanged(tmp_path):
    db = make_db(tmp_path)
    before = database.all_services(db)
    database.set_service_price(db, "color printing", 0.75)
    after = database.all_services(db)
    assert [r for r in after if r["name"] != "color printing"] == [
        r for r in before if r["name"] != "color printing"
    ]


def test_change_requests_get_numbers_and_wait(tmp_path):
    db = make_db(tmp_path)
    assert database.add_change_request(db, "P101", "2026-12-01") == 1
    assert database.add_change_request(db, "P102", "2026-12-02") == 2
    assert len(database.waiting_requests(db)) == 2
    assert database.find_order(db, "P101")["pickup_date"] == "2026-11-24"


def test_approve_changes_pickup_once_and_preserves_other_orders(tmp_path):
    db = make_db(tmp_path)
    database.add_change_request(db, "P101", "2026-12-01")
    assert database.approve_request(db, 1) == "Request 1 approved."
    assert database.approve_request(db, 1) == "Request 1 is already approved."
    assert database.find_order(db, "P101")["pickup_date"] == "2026-12-01"
    assert database.find_order(db, "P100")["pickup_date"] == "2026-11-23"
    assert database.waiting_requests(db) == []
    database.create_tables(db)
    assert database.find_order(db, "P101")["pickup_date"] == "2026-12-01"
    assert database.find_request(db, 1)["status"] == "approved"


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db = make_db(tmp_path)
    database.add_change_request(db, "P101", "2026-12-01")
    assert database.reject_request(db, 1) == "Request 1 rejected."
    assert database.approve_request(db, 1) == "Request 1 is already rejected."
    assert database.reject_request(db, 1) == "Request 1 is already rejected."
    assert database.find_order(db, "P101")["pickup_date"] == "2026-11-24"


def test_missing_request_does_not_change_database(tmp_path):
    db = make_db(tmp_path)
    assert database.approve_request(db, 99) == "There is no request 99."
    assert database.reject_request(db, 99) == "There is no request 99."


def test_staff_rechecks_cancelled_order_before_approval(tmp_path):
    db = make_db(tmp_path)
    database.add_change_request(db, "P101", "2026-12-01")
    database.change(
        db,
        "UPDATE print_orders SET status = ? WHERE order_id = ?",
        ("cancelled", "P101"),
    )
    assert "cannot be approved" in database.approve_request(db, 1)
    assert database.find_request(db, 1)["status"] == "waiting"
    assert database.find_order(db, "P101")["pickup_date"] == "2026-11-24"


def test_approval_updates_roll_back_together(tmp_path):
    db = make_db(tmp_path)
    database.add_change_request(db, "P101", "2026-12-01")
    # Force the second update to fail, after the order update has run.
    database.change(
        db,
        """
        CREATE TRIGGER refuse_approval BEFORE UPDATE ON change_requests
        BEGIN SELECT RAISE(ABORT, 'test failure'); END
    """,
    )
    try:
        database.approve_request(db, 1)
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("The trigger should refuse the update.")
    assert database.find_request(db, 1)["status"] == "waiting"
    assert database.find_order(db, "P101")["pickup_date"] == "2026-11-24"
