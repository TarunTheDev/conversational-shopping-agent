import json
import os
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple


class Catalog:
    def __init__(self, path: str):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.items = data.get("items", [])
        # index by id for quick lookup
        self.by_id = {it["id"]: it for it in self.items}

    def find_by_name(self, name: str) -> Optional[Dict]:
        key = name.lower().strip()
        # exact substring match search
        for it in self.items:
            if key == it["name"].lower() or key in it["name"].lower():
                return it
        # fallback: match first token
        for it in self.items:
            if key.split()[0] in it["name"].lower():
                return it
        return None


class Cart:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        # map item_id -> quantity
        self.items: Dict[str, int] = {}

    def add(self, item_id: str, qty: int = 1):
        if item_id in self.items:
            self.items[item_id] += qty
        else:
            self.items[item_id] = qty

    def remove(self, item_id: str):
        if item_id in self.items:
            del self.items[item_id]

    def update(self, item_id: str, qty: int):
        if qty <= 0:
            self.remove(item_id)
        else:
            self.items[item_id] = qty

    def list_items(self) -> List[Tuple[Dict, int]]:
        out = []
        for item_id, qty in self.items.items():
            item = self.catalog.by_id.get(item_id)
            if item:
                out.append((item, qty))
        return out

    def total(self) -> float:
        t = 0.0
        for item_id, qty in self.items.items():
            item = self.catalog.by_id.get(item_id)
            if item:
                t += float(item.get("price", 0.0)) * qty
        return round(t, 2)


RECIPES = {
    "peanut butter sandwich": ["Whole Wheat Bread", "Peanut Butter", "Grape Jelly"],
    "pasta for two": ["Spaghetti Pasta", "Tomato Pasta Sauce", "Cheddar Cheese"],
    "fruit snack": ["Red Apples (4)", "Bananas (6)"]
}


class OrderAgent:
    def __init__(self, catalog_path: str, orders_dir: str = "orders"):
        self.catalog = Catalog(catalog_path)
        self.cart = Cart(self.catalog)
        self.orders_dir = orders_dir
        os.makedirs(self.orders_dir, exist_ok=True)

    def _find_item_and_add(self, name: str, qty: int = 1) -> Optional[Dict]:
        item = self.catalog.find_by_name(name)
        if not item:
            return None
        self.cart.add(item["id"], qty)
        return item

    def add_item(self, name: str, qty: int = 1) -> str:
        item = self._find_item_and_add(name, qty)
        if item:
            return f"Added {qty} x {item['name']} to cart."
        return f"Item '{name}' not found in catalog."

    def remove_item(self, name: str) -> str:
        item = self.catalog.find_by_name(name)
        if not item:
            return f"Item '{name}' not found in catalog."
        self.cart.remove(item["id"])
        return f"Removed {item['name']} from cart."

    def ingredients_for(self, dish: str) -> str:
        key = dish.lower().strip()
        items = RECIPES.get(key)
        if not items:
            return f"I don't know a recipe for '{dish}'."
        added = []
        for it_name in items:
            item = self.catalog.find_by_name(it_name)
            if item:
                self.cart.add(item["id"], 1)
                added.append(item["name"])
        if added:
            return f"Added {', '.join(added)} to your cart for '{dish}'."
        return f"Couldn't match any recipe items for '{dish}' to the catalog."

    def show_cart(self) -> str:
        lines = []
        for item, qty in self.cart.list_items():
            lines.append(f"{qty} x {item['name']} - ${item['price']}")
        total = self.cart.total()
        if not lines:
            return "Your cart is empty."
        return "\n".join(lines) + f"\nTotal: ${total}"

    def place_order(self, customer: Optional[str] = None, address: Optional[str] = None) -> Dict:
        order = {
            "id": f"order_{int(time.time())}",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "customer": customer or "anonymous",
            "address": address or "",
            "items": [],
            "total": self.cart.total(),
        }
        for item, qty in self.cart.list_items():
            order["items"].append({
                "id": item["id"],
                "name": item["name"],
                "price": item.get("price", 0.0),
                "quantity": qty,
            })

        filename = os.path.join(self.orders_dir, f"{order['id']}.json")
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(order, f, indent=2)

        # reset cart after placing order
        self.cart = Cart(self.catalog)
        return order


def repl(agent: OrderAgent):
    print("Welcome to the Food & Grocery Ordering Assistant!")
    print("Type commands like: 'add 2 milk', 'ingredients for peanut butter sandwich', 'list', 'place order', 'quit'")
    while True:
        try:
            raw = input("> ").strip()
        except EOFError:
            break
        if not raw:
            continue
        if raw.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
        if raw.lower().startswith("add "):
            parts = raw.split()
            # support: add 2 milk OR add milk
            if parts[1].isdigit():
                qty = int(parts[1])
                name = " ".join(parts[2:])
            else:
                qty = 1
                name = " ".join(parts[1:])
            print(agent.add_item(name, qty))
            continue
        if raw.lower().startswith("ingredients for "):
            dish = raw[len("ingredients for "):]
            print(agent.ingredients_for(dish))
            continue
        if raw.lower() in ("list", "show cart", "what's in my cart", "whats in my cart"):
            print(agent.show_cart())
            continue
        if raw.lower().startswith("remove "):
            name = raw[len("remove "):]
            print(agent.remove_item(name))
            continue
        if raw.lower() in ("place order", "place my order", "i'm done", "im done", "checkout"):
            name = input("Customer name (optional): ").strip()
            addr = input("Address (optional): ").strip()
            order = agent.place_order(customer=name or None, address=addr or None)
            print("Order placed:")
            print(json.dumps(order, indent=2))
            continue
        print("Sorry, I didn't understand that. Try 'add', 'ingredients for', 'list', 'remove', or 'place order'.")


if __name__ == "__main__":
    base = os.path.dirname(__file__)
    catalog_path = os.path.join(base, "catalog.json")
    agent = OrderAgent(catalog_path=catalog_path, orders_dir=os.path.join(base, "orders"))
    repl(agent)
