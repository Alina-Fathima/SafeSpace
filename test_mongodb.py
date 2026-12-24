import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Load environment variables from the .env file
load_dotenv(Path(__file__).resolve().parent / ".env")

# Read MongoDB connection string
uri = os.getenv("MONGODB_URI")

if not uri:
    print("ERROR: MONGODB_URI not found in .env file.")

else:
    client = None

    try:
        print("Connecting to MongoDB Atlas...")

        client = MongoClient(
            uri,
            serverSelectionTimeoutMS=20000
        )

        # Test the connection
        client.admin.command("ping")

        print("SUCCESS: Connected to MongoDB Atlas!")

        # Select database and collection
        db = client["SafeSpaceDB"]
        collection = db["connection_test"]

        # Insert a test document
        result = collection.insert_one({
            "message": "MongoDB Atlas connection successful",
            "status": "Connected"
        })

        print("\nINSERT SUCCESSFUL")
        print("Inserted ID:", result.inserted_id)

        # Read the inserted document
        document = collection.find_one({
            "_id": result.inserted_id
        })

        print("\nREAD SUCCESSFUL")
        print(document)

        # Update the document
        collection.update_one(
            {"_id": result.inserted_id},
            {"$set": {"status": "Updated"}}
        )

        print("\nUPDATE SUCCESSFUL")

        # Read the updated document
        updated_document = collection.find_one({
            "_id": result.inserted_id
        })

        print(updated_document)

        # Delete the test document
        collection.delete_one({
            "_id": result.inserted_id
        })

        print("\nDELETE SUCCESSFUL")
        print("Test document deleted.")

    except PyMongoError as error:
        print("\nMongoDB connection or database operation failed.")
        print("Error:", error)

    finally:
        if client is not None:
            client.close()
            print("\nMongoDB connection closed.")