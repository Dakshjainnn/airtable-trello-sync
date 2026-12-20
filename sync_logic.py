import logging
import re # We'll use this to extract the Airtable ID from the Trello card description

# Set up logging for the sync logic
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Regex pattern to find the Airtable ID we embedded in the Trello card description
# Looks for "Linked Lead (Airtable ID): recxxxxxxxxxxxxxxx"
AIRTABLE_ID_PATTERN = re.compile(r"Linked Lead \(Airtable ID\):\s*(rec[a-zA-Z0-9]+)")

def run_forward_sync(airtable_client, trello_client):
    """
    Sync Direction 1: Lead Tracker (Airtable) -> Work Tracker (Trello)
    Goal: Ensure every active Lead has a corresponding Trello Task. (Idempotency)
    """
    logging.info("--- Starting Forward Sync (Airtable -> Trello) ---")
    
    # 1. Read all leads from Airtable
    leads = airtable_client.get_all_leads()
    active_leads = [
        lead for lead in leads 
        if lead.get('fields', {}).get('Status') not in ('LOST')
    ]
    logging.info(f"Found {len(active_leads)} active leads to check for tasks.")

    for lead in active_leads:
        # Airtable record ID is the key ID we use for lookups/updates
        airtable_id = lead['id'] 
        fields = lead.get('fields', {})
        trello_task_id = fields.get('Trello Task ID')
        lead_name = fields.get('Name', 'Unknown Lead')

        # 2. Idempotency Check: Does a task already exist?
        if trello_task_id:
            logging.debug(f"Task already exists for {lead_name}. ID: {trello_task_id}. Skipping.")
            continue # Skip this lead if the Trello ID is already present

        # 3. Create Task if it doesn't exist
        logging.info(f"Creating NEW Trello Task for Lead: {lead_name}")
        
        # Attempt to create the task in the TODO list
        new_trello_id = trello_client.create_task(lead) 
        
        # 4. Update Airtable with Trello ID (Crucial for idempotency)
        if new_trello_id:
            airtable_client.update_lead_trello_id(airtable_id, new_trello_id)
        else:
            logging.warning(f"Failed to create Trello Task for {lead_name}. Cannot update Airtable.")

    logging.info("--- Forward Sync Complete ---")


def run_reverse_sync(airtable_client, trello_client):
    """
    Sync Direction 2: Work Tracker (Trello) -> Lead Tracker (Airtable)
    Goal: Update Lead status when Task status changes (e.g., Task is Done -> Lead is Qualified).
    """
    logging.info("--- Starting Reverse Sync (Trello -> Airtable) ---")
    
    # We only care about cards that are in the "Done" list for this simple sync
    done_cards = trello_client.get_cards_in_list(trello_client.done_list_id)
    
    # The status we want to set in Airtable when a card is in the 'Done' list
    NEW_AIRTABLE_STATUS = 'QUALIFIED' 

    for card in done_cards:
        # Extract the Airtable ID from the card description
        match = AIRTABLE_ID_PATTERN.search(card.get('desc', ''))
        
        if not match:
            logging.warning(f"Could not find Airtable ID in Trello Card '{card['name']}'. Skipping.")
            continue

        airtable_id_to_update = match.group(1)
        
        # 1. Update Lead Status in Airtable
        logging.info(f"Task '{card['name']}' is DONE. Updating Airtable Lead {airtable_id_to_update} to {NEW_AIRTABLE_STATUS}.")
        airtable_client.update_lead_status(airtable_id_to_update, NEW_AIRTABLE_STATUS)
        
        # 2. Idempotency for Reverse Sync (Optional but good practice):
        # Once the status is synced, we can move the card out of the processing list 
        # (e.g., archive it) so it's not processed again on the next run.
        # This keeps the 'Done' list clean and makes the reverse sync idempotent.
        # We won't implement archiving here for simplicity, but it's a critical concept.
        
    logging.info("--- Reverse Sync Complete ---")