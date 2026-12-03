"""The same one-task JSON-lines transport as the frozen eager generator."""
from deferred import generate
from serve import exchange, read_message, send


if __name__ == "__main__":
    inputs = read_message()
    if set(inputs) != {"task", "sources"}:
        raise ValueError("Expected only the task and fixed sources")
    send({"result": generate(inputs["task"], inputs["sources"], exchange)})
