import os
import requests
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class TrelloClient:
    """
    Client for interacting with the Trello (Work Tracker) REST API.
    Handles creating and updating task cards.
    """
    def __init__(self, api_key, token, todo_list_id, done_list_id):
        self.api_key = api_key
        self.token = token
        self.todo_list_id = todo_list_id # The Trello List ID for new/open tasks
        self.done_list_id = done_list_id # The Trello List ID for completed tasks
        self.base_url = "https://trello.com/u/dakshjain14/boards"
        # Trello requires key and token as query parameters for most endpoints
        self.auth_params = {
            "key": self.api_key,
            "token": self.token
        }

    def _handle_request_error(self, response, context):
        """Logs detailed error information for non-2xx responses."""
        if response.status_code not in (200, 201):
            logging.error(f"Trello API failed for {context}. "
                          f"Status: {response.status_code}. "
                          f"Response: {response.text}")
            # Raise an exception to be handled by the main sync logic
            response.raise_for_status()
        return response.json()

    # --- Core Functional Requirements ---

    def create_task(self, lead_data, list_id=None):
        """
        Creates a new Trello Card (Task) for a new Lead.
        The lead's Airtable ID is included in the description for reverse lookups.
        """
        # Determine the list ID, defaulting to the TODO list
        target_list_id = list_id if list_id else self.todo_list_id
        
        # We'll use the Lead's name as the Task title
        task_title = f"Follow-up: {lead_data['fields']['Name']}"
        
        # IMPORTANT: Store the Airtable Record ID in the card description/notes 
        # so we can link it back when the Trello card is updated.
        description = (
            f"Linked Lead (Airtable ID): {lead_data['id']}\n"
            f"Email: {lead_data['fields']['Email']}"
        )

        create_url = f"{self.base_url}/cards"
        
        # Combine authentication parameters with card data
        payload = {
            "name": task_title,
            "desc": description,
            "idList": target_list_id,
            **self.auth_params 
        }

        logging.info(f"Creating Trello Task for Lead: {lead_data['fields']['Name']}")
        try:
            response = requests.post(create_url, params=payload)
            card_data = self._handle_request_error(response, f"create_task for {task_title}")
            
            # The Trello Card ID is what we need to save back to Airtable
            trello_card_id = card_data['id'] 
            logging.info(f"Successfully created Trello Task. ID: {trello_card_id}")
            return trello_card_id
        
        except requests.exceptions.RequestException:
            # Error already logged
            return None
    
    def get_cards_in_list(self, list_id):
        """
        Fetches all cards within a specific Trello list (e.g., the 'Done' list).
        Used for the Task -> Lead reverse sync.
        """
        url = f"{self.base_url}/lists/{list_id}/cards"
        logging.info(f"Fetching cards from Trello List ID: {list_id}")
        
        try:
            response = requests.get(url, params=self.auth_params)
            card_data = self._handle_request_error(response, f"get_cards_in_list for {list_id}")
            logging.info(f"Found {len(card_data)} cards in List ID: {list_id}")
            # This returns a list of dictionaries, where each dict is a Trello card
            return card_data
            
        except requests.exceptions.RequestException:
            # Log the exception and return an empty list to indicate no cards were retrieved
            logging.exception(f"Request to Trello failed while fetching cards for list {list_id}")
            return []