import os
import logging
from dotenv import load_dotenv

# Import the clients and sync logic
from airtable_client import AirtableClient
from trello_client import TrelloClient
from sync_logic import run_forward_sync, run_reverse_sync

# Set up logging for the main script
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    """
    Main function to initialize clients and run the two-way sync.
    """
    logging.info("Starting Automation & Integration Sync Process...")
    
    # Load environment variables from .env file
    load_dotenv()

    # --- Configuration Retrieval ---
    # Air table
    AIRTABLE_PAT = os.getenv("AIRTABLE_PAT")
    AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")
    AIRTABLE_TABLE_NAME = os.getenv("AIRTABLE_TABLE_NAME")

    # Trello
    TRELLO_API_KEY = os.getenv("TRELLO_API_KEY")
    TRELLO_API_TOKEN = os.getenv("TRELLO_API_TOKEN")
    TRELLO_TODO_LIST_ID = os.getenv("TRELLO_TODO_LIST_ID")
    TRELLO_DONE_LIST_ID = os.getenv("TRELLO_DONE_LIST_ID")

    # Basic check for essential config
    if not all([AIRTABLE_PAT, TRELLO_API_KEY, TRELLO_API_TOKEN]):
        logging.error("Missing essential API keys/tokens in .env file. Exiting.")
        return

    # --- Initialization ---
    try:
        airtable_client = AirtableClient(
            pat=AIRTABLE_PAT,
            base_id=AIRTABLE_BASE_ID,
            table_name=AIRTABLE_TABLE_NAME
        )
        trello_client = TrelloClient(
            api_key=TRELLO_API_KEY,
            token=TRELLO_API_TOKEN,
            todo_list_id=TRELLO_TODO_LIST_ID,
            done_list_id=TRELLO_DONE_LIST_ID
        )
        logging.info("Clients initialized successfully.")
    except Exception as e:
        logging.critical(f"Failed to initialize clients due to configuration error: {e}")
        return # Stop execution if initialization fails

    # --- Run Syncs ---
    # 1. Run the forward sync (Airtable -> Trello)
    run_forward_sync(airtable_client, trello_client)

    # 2. Run the reverse sync (Trello -> Airtable)
    run_reverse_sync(airtable_client, trello_client)

    logging.info("Automation & Integration Sync Process Completed.")


if __name__ == "__main__":
    main()