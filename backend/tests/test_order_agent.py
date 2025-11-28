import os
import json
import shutil
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from order_agent import OrderAgent


def test_add_items_and_place_order(tmp_path):
    base = tmp_path / "project"
    base.mkdir()
    
    src_catalog = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "catalog.json"))
    catalog_dst = base / "catalog.json"
    shutil.copy(src_catalog, str(catalog_dst))

    orders_dir = base / "orders"
    agent = OrderAgent(catalog_path=str(catalog_dst), orders_dir=str(orders_dir))

    resp = agent.add_item("milk", qty=2)
    assert "Added" in resp

    resp = agent.ingredients_for("peanut butter sandwich")
    assert "Added" in resp

    cart_str = agent.show_cart()
    assert "milk" in cart_str.lower()
    assert "peanut" in cart_str.lower()

    order = agent.place_order(customer="Test User", address="123 Test St")
    order_file = os.path.join(str(orders_dir), f"{order['id']}.json")
    assert os.path.exists(order_file)
    
    with open(order_file, "r", encoding="utf-8") as f:
        saved = json.load(f)
    assert saved["customer"] == "Test User"
    assert isinstance(saved["items"], list)
