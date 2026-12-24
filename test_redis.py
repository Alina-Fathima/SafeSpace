import os
from pathlib import Path

import redis
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

client = None

try:
    host = os.getenv("REDIS_HOST")
    port = os.getenv("REDIS_PORT")
    password = os.getenv("REDIS_PASSWORD")

    if not host or not port or not password:
        raise ValueError("Check REDIS_HOST, REDIS_PORT and REDIS_PASSWORD in .env")

    client = redis.Redis(
        host=host,
        port=int(port),
        username=os.getenv("REDIS_USERNAME", "default"),
        password=password,
        ssl=os.getenv("REDIS_SSL", "false").lower() == "true",
        decode_responses=True,
        socket_connect_timeout=15,
        socket_timeout=15,
    )

    # Test the connection
    print("Connecting to Redis Cloud...")
    print("PING:", client.ping())
    print("SUCCESS: Connected to Redis Cloud!")

    key = "safespace:test:incident:001"

    # CREATE
    client.set(key, "Streetlight incident reported")
    print("\nCREATE SUCCESSFUL")
    print("Stored:", client.get(key))

    # READ
    print("\nREAD SUCCESSFUL")
    print("Retrieved:", client.get(key))

    # UPDATE
    client.set(key, "Streetlight incident assigned to maintenance")
    print("\nUPDATE SUCCESSFUL")
    print("Updated:", client.get(key))

    # DELETE
    deleted = client.delete(key)
    print("\nDELETE SUCCESSFUL")
    print("Keys deleted:", deleted)
    print("Value after deletion:", client.get(key))

except (redis.RedisError, ValueError) as error:
    print("\nRedis connection or operation failed.")
    print("Error:", error)

finally:
    if client is not None:
        client.close()
        print("\nRedis connection closed.")