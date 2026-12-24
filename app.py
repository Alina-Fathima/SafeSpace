import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import redis
import streamlit as st
from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="SafeSpace | Campus Safety",
    page_icon="🛡️",
    layout="wide"
)

load_dotenv(Path(__file__).resolve().parent / ".env")

# --------------------------------------------------
# DATABASE CONNECTIONS
# --------------------------------------------------

@st.cache_resource
def get_mongodb():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise ValueError("MONGODB_URI is missing from .env")

    client = MongoClient(uri, serverSelectionTimeoutMS=15000)
    client.admin.command("ping")

    db = client["SafeSpaceDB"]
    return db["incidents"]


@st.cache_resource
def get_redis():
    host = os.getenv("REDIS_HOST")
    port = os.getenv("REDIS_PORT")
    password = os.getenv("REDIS_PASSWORD")

    if not host or not port or not password:
        raise ValueError("Redis settings are missing from .env")

    client = redis.Redis(
        host=host,
        port=int(port),
        username=os.getenv("REDIS_USERNAME", "default"),
        password=password,
        ssl=os.getenv("REDIS_SSL", "false").lower() == "true",
        decode_responses=True,
        socket_connect_timeout=10,
        socket_timeout=10,
    )

    client.ping()
    return client


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("🛡️ SafeSpace")
st.subheader("Smart Campus Safety and Incident Management System")
st.caption("A NoSQL course project using MongoDB Atlas and Redis Cloud.")

try:
    incidents = get_mongodb()
    redis_client = get_redis()

    st.success("MongoDB Atlas and Redis Cloud are connected.")

except (PyMongoError, RedisError, ValueError, OSError) as error:
    st.error("Could not connect to one or both databases.")
    st.caption("Check your .env settings and cloud database status.")
    st.code(str(error))
    st.stop()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_incidents():
    return list(
        incidents.find().sort("created_at", DESCENDING)
    )


def cache_incident_status(incident):
    redis_client.setex(
        f"safespace:incident:{incident['incident_id']}:status",
        3600,
        incident["status"]
    )


def clear_incident_cache(incident_id):
    redis_client.delete(
        f"safespace:incident:{incident_id}:status"
    )


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Report Incident",
        "View Incidents",
        "Update Incident",
        "Delete Incident",
        "Redis Demonstration"
    ]
)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":
    st.header("Campus Safety Dashboard")

    try:
        all_incidents = get_incidents()

        total = len(all_incidents)
        open_count = sum(
            item.get("status") == "Open"
            for item in all_incidents
        )
        investigating = sum(
            item.get("status") == "Under Investigation"
            for item in all_incidents
        )
        resolved = sum(
            item.get("status") == "Resolved"
            for item in all_incidents
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Incidents", total)
        col2.metric("Open", open_count)
        col3.metric("Under Investigation", investigating)
        col4.metric("Resolved", resolved)

        st.divider()
        st.subheader("Recent Incidents")

        if all_incidents:
            for item in all_incidents[:5]:
                with st.container(border=True):
                    st.write(
                        f"**{item.get('title', 'Untitled')}**"
                    )
                    st.write(
                        f"ID: {item.get('incident_id', '')}"
                    )
                    st.write(
                        f"Category: {item.get('category', '')}"
                    )
                    st.write(
                        f"Location: {item.get('location', '')}"
                    )
                    st.write(
                        f"Status: {item.get('status', 'Open')}"
                    )
        else:
            st.info("No incidents have been reported yet.")

    except PyMongoError as error:
        st.error(f"Could not load dashboard: {error}")


# --------------------------------------------------
# CREATE INCIDENT
# --------------------------------------------------

elif page == "Report Incident":
    st.header("Report a Campus Incident")

    with st.form("incident_form", clear_on_submit=True):
        title = st.text_input("Incident title")

        category = st.selectbox(
            "Category",
            [
                "Security",
                "Harassment",
                "Medical Emergency",
                "Infrastructure",
                "Lighting",
                "Other"
            ]
        )

        location = st.text_input(
            "Location",
            placeholder="Example: Library entrance"
        )

        description = st.text_area("Description")

        priority = st.selectbox(
            "Priority",
            ["Low", "Medium", "High", "Critical"]
        )

        reporter = st.text_input(
            "Reporter name (optional)"
        )

        submitted = st.form_submit_button(
            "Submit Incident",
            type="primary"
        )

        if submitted:
            if not title.strip() or not location.strip():
                st.error("Enter an incident title and location.")

            elif not description.strip():
                st.error("Please describe the incident.")

            else:
                incident = {
                    "incident_id": str(uuid.uuid4())[:8].upper(),
                    "title": title.strip(),
                    "category": category,
                    "location": location.strip(),
                    "description": description.strip(),
                    "priority": priority,
                    "reporter": reporter.strip() or "Anonymous",
                    "status": "Open",
                    "created_at": datetime.now(timezone.utc).isoformat()
                }

                try:
                    incidents.insert_one(incident)
                    cache_incident_status(incident)

                    st.success(
                        "Incident successfully reported!"
                    )
                    st.code(incident["incident_id"])

                except (PyMongoError, RedisError) as error:
                    st.error(f"Could not save the incident: {error}")


# --------------------------------------------------
# READ INCIDENTS
# --------------------------------------------------

elif page == "View Incidents":
    st.header("All Campus Incidents")

    try:
        all_incidents = get_incidents()

        if all_incidents:
            st.dataframe(
                [
                    {
                        "Incident ID": item.get("incident_id"),
                        "Title": item.get("title"),
                        "Category": item.get("category"),
                        "Location": item.get("location"),
                        "Priority": item.get("priority"),
                        "Status": item.get("status"),
                        "Reporter": item.get("reporter"),
                        "Created At": item.get("created_at")
                    }
                    for item in all_incidents
                ],
                use_container_width=True,
                hide_index=True
            )

            selected_id = st.selectbox(
                "Choose an incident to view",
                [item["incident_id"] for item in all_incidents]
            )

            selected = next(
                item for item in all_incidents
                if item["incident_id"] == selected_id
            )

            with st.expander("View incident details"):
                st.json(
                    {
                        key: value
                        for key, value in selected.items()
                        if key != "_id"
                    }
                )

        else:
            st.info("No incidents found. Report one first.")

    except PyMongoError as error:
        st.error(f"Could not retrieve incidents: {error}")


# --------------------------------------------------
# UPDATE INCIDENT
# --------------------------------------------------

elif page == "Update Incident":
    st.header("Update Incident")

    try:
        all_incidents = get_incidents()

        if not all_incidents:
            st.info("Report an incident before updating one.")

        else:
            ids = [
                item["incident_id"] for item in all_incidents
            ]

            selected_id = st.selectbox(
                "Select incident",
                ids
            )

            selected = next(
                item for item in all_incidents
                if item["incident_id"] == selected_id
            )

            st.write(f"**Title:** {selected['title']}")

            with st.form("update_form"):
                new_status = st.selectbox(
                    "New status",
                    ["Open", "Under Investigation", "Resolved"],
                    index=[
                        "Open",
                        "Under Investigation",
                        "Resolved"
                    ].index(selected.get("status", "Open"))
                )

                new_priority = st.selectbox(
                    "New priority",
                    ["Low", "Medium", "High", "Critical"],
                    index=[
                        "Low", "Medium", "High", "Critical"
                    ].index(selected.get("priority", "Medium"))
                )

                update_button = st.form_submit_button(
                    "Save Changes",
                    type="primary"
                )

                if update_button:
                    incidents.update_one(
                        {"incident_id": selected_id},
                        {
                            "$set": {
                                "status": new_status,
                                "priority": new_priority,
                                "updated_at": datetime.now(
                                    timezone.utc
                                ).isoformat()
                            }
                        }
                    )

                    updated = incidents.find_one(
                        {"incident_id": selected_id},
                        {"_id": 0}
                    )

                    try:
                        cache_incident_status(updated)
                    except RedisError:
                        st.warning(
                            "MongoDB was updated, but the Redis cache "
                            "could not be refreshed."
                        )

                    st.success("Incident updated successfully!")
                    st.rerun()

    except (PyMongoError, ValueError) as error:
        st.error(f"Could not update incident: {error}")


# --------------------------------------------------
# DELETE INCIDENT
# --------------------------------------------------

elif page == "Delete Incident":
    st.header("Delete Incident")

    try:
        all_incidents = get_incidents()

        if not all_incidents:
            st.info("There are no incidents to delete.")

        else:
            incident_map = {
                f"{item['incident_id']} — {item['title']}":
                item["incident_id"]
                for item in all_incidents
            }

            label = st.selectbox(
                "Select incident to delete",
                list(incident_map.keys())
            )

            confirm = st.checkbox(
                "I confirm that I want to permanently delete this incident."
            )

            if st.button("Delete Incident", type="primary"):
                if not confirm:
                    st.warning("Please confirm the deletion first.")

                else:
                    incident_id = incident_map[label]

                    incidents.delete_one(
                        {"incident_id": incident_id}
                    )

                    try:
                        clear_incident_cache(incident_id)
                    except RedisError:
                        st.warning(
                            "The incident was deleted, but its Redis "
                            "cache key could not be cleared."
                        )

                    st.success("Incident deleted successfully!")
                    st.rerun()

    except PyMongoError as error:
        st.error(f"Could not delete incident: {error}")


# --------------------------------------------------
# REDIS DEMONSTRATION
# --------------------------------------------------

elif page == "Redis Demonstration":
    st.header("Redis Key-Value Demonstration")

    st.write(
        "Redis stores an incident's status under a unique key. "
        "The example below uses a separate demonstration key."
    )

    demo_key = "safespace:demo:incident-status"

    with st.form("redis_demo_form"):
        demo_value = st.text_input(
            "Status value",
            value="Open"
        )

        save_demo = st.form_submit_button(
            "Store / Update Redis Value"
        )

        if save_demo:
            try:
                redis_client.setex(
                    demo_key,
                    3600,
                    demo_value
                )
                st.success("Redis value stored successfully.")

            except RedisError as error:
                st.error(f"Redis write failed: {error}")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Read Redis Value"):
            try:
                value = redis_client.get(demo_key)

                if value is None:
                    st.info("No value exists for this key.")
                else:
                    st.write("**Key:**", demo_key)
                    st.write("**Value:**", value)

            except RedisError as error:
                st.error(f"Redis read failed: {error}")

    with col2:
        if st.button("Delete Redis Value"):
            try:
                deleted = redis_client.delete(demo_key)

                if deleted:
                    st.success("Redis key deleted.")
                else:
                    st.info("The key did not exist.")

            except RedisError as error:
                st.error(f"Redis delete failed: {error}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.caption(
    "SafeSpace | Academic demonstration project | "
    "MongoDB Atlas + Redis Cloud + Python Streamlit"
)