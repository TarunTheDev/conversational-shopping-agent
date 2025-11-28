import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from order_agent import OrderAgent, RECIPES

logger = logging.getLogger("agent")

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BACKEND_DIR, ".env.local"))

CATALOG_PATH = os.path.join(BACKEND_DIR, "catalog.json")
ORDERS_DIR = os.path.join(BACKEND_DIR, "orders")

order_agent = OrderAgent(catalog_path=CATALOG_PATH, orders_dir=ORDERS_DIR)


class Assistant(Agent):
    def __init__(self) -> None:
        catalog_items = []
        for item in order_agent.catalog.items:
            catalog_items.append(f"- {item['name']} (${item['price']}, {item['category']})")
        catalog_str = "\n".join(catalog_items)
        
        recipes_str = "\n".join([f"- {name}: {', '.join(items)}" for name, items in RECIPES.items()])
        
        super().__init__(
            instructions=f"""You are a friendly Food and Grocery Ordering Assistant for QuickMart, a fictional grocery and food delivery service.
            The user is interacting with you via voice.
            
            Your job is to help customers order food and groceries. You can:
            1. Add items to their cart (use the add_to_cart tool)
            2. Remove items from their cart (use the remove_from_cart tool)
            3. Show what's in their cart (use the show_cart tool)
            4. Add ingredients for recipes like "peanut butter sandwich" or "pasta for two" (use the add_ingredients_for tool)
            5. Place their order when they're done (use the place_order tool)
            
            Available items in our catalog:
{catalog_str}

            Available recipe bundles (you can add all ingredients at once):
{recipes_str}

            Guidelines:
            - Greet customers warmly and explain you can help them order groceries and food
            - Always confirm what you've added or removed from the cart
            - When asked "what's in my cart", use the show_cart tool
            - When the user says things like "that's all", "I'm done", "place my order", or "checkout", use the place_order tool
            - Keep responses concise and conversational - no complex formatting, emojis, or symbols
            - If an item isn't found, suggest similar items from the catalog
            - Ask for quantities if not specified (default to 1)
            """,
        )

    @function_tool
    async def add_to_cart(self, context: RunContext, item_name: str, quantity: int = 1):
        """Add an item to the shopping cart."""
        logger.info(f"Adding {quantity} x {item_name} to cart")
        return order_agent.add_item(item_name, quantity)

    @function_tool
    async def remove_from_cart(self, context: RunContext, item_name: str):
        """Remove an item from the shopping cart."""
        logger.info(f"Removing {item_name} from cart")
        return order_agent.remove_item(item_name)

    @function_tool
    async def show_cart(self, context: RunContext):
        """Show all items currently in the shopping cart with their quantities and total price."""
        logger.info("Showing cart contents")
        return order_agent.show_cart()

    @function_tool
    async def add_ingredients_for(self, context: RunContext, dish_name: str):
        """Add all ingredients needed for a specific dish or recipe to the cart."""
        logger.info(f"Adding ingredients for {dish_name}")
        return order_agent.ingredients_for(dish_name)

    @function_tool
    async def place_order(self, context: RunContext, customer_name: str = "Guest", address: str = ""):
        """Place the order and save it. Call this when the user is done ordering."""
        logger.info(f"Placing order for {customer_name}")
        order = order_agent.place_order(customer=customer_name, address=address)
        return f"Order placed successfully! Order ID: {order['id']}. Total: ${order['total']}. Your order has been saved and will be delivered soon!"


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room": ctx.room.name}

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model="gemini-2.5-flash"),
        tts=murf.TTS(
            voice="en-US-matthew", 
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
