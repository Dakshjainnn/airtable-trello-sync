import os
import requests
import logging

# Set up basic logging for the module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AirtableClient:
    """
    Client for interacting with the Airtable (Lead Tracker) REST API.
    Handles fetching leads and updating lead records.
    """
    def __init__(self, api_key, base_id, table_name):
        self.pat = pat
        self.base_id = base_id
        self.table_name = table_name
        # The base URL for the Airtable API
        self.base_url = f"https://airtable.com/{self.base_id}/{self.table_name}"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def _handle_request_error(self, response, context):
        """Logs detailed error information for non-2xx responses."""
        if response.status_code != 200:
            logging.error(f"Airtable API failed for {context}. "
                          f"Status: {response.status_code}. "
                          f"Response: {response.text}")
            # Raise an exception to be handled by the main sync logic
            response.raise_for_status()
        return response.json()

    # --- Core Functional Requirements ---

    def get_all_leads(self):
        """
        Reads all leads from the Airtable table.
        Airtable uses pagination, so we loop until we get all records.
        """
        logging.info(f"Fetching all leads from {self.table_name}...")
        all_leads = []
        offset = None

        while True:
            params = {}
            if offset:
                params['offset'] = offset

            try:
                response = requests.get(self.base_url, headers=self.headers, params=params)
                data = self._handle_request_error(response, "get_all_leads")

                # The 'records' key holds the list of lead records
                all_leads.extend(data.get('records', []))
                
                # Check for pagination (if 'offset' is present, there are more pages)
                offset = data.get('offset')
                if not offset:
                    break

            except requests.exceptions.RequestException as e:
                # Basic error handling for connection issues, timeouts, etc.
                logging.error(f"Network or connection error while fetching leads: {e}")
                return [] # Return empty list to avoid crashing on error

        logging.info(f"Successfully fetched {len(all_leads)} leads.")
        return all_leads

    def update_lead_trello_id(self, airtable_record_id, trello_card_id):
        """
        Updates a specific lead record with the Trello Task ID.
        This is critical for **idempotency**.
        """
        logging.info(f"Updating Lead ID {airtable_record_id} with Trello ID: {trello_card_id}")
        
        # Structure the data to update the Trello Task ID field
        update_data = {
            "records": [
                {
                    "id": airtable_record_id,
                    "fields": {
                        "Trello Task ID": trello_card_id
                    }
                }
            ]
        }
        
        try:
            # Airtable uses a PATCH request for updating specific fields
            response = requests.patch(self.base_url, headers=self.headers, json=update_data)
            self._handle_request_error(response, f"update_lead_trello_id for record {airtable_record_id}")
            logging.info(f"Successfully set Trello ID for Lead {airtable_record_id}.")
            return True
        
        except requests.exceptions.RequestException:
            # Error already logged in _handle_request_error
            return False

    def update_lead_status(self, airtable_record_id, new_status):
        """
        Updates the lead's 'Status' field based on an action in the Work Tracker.
        """
        logging.info(f"Updating Lead ID {airtable_record_id} status to: {new_status}")
        
        update_data = {
            "records": [
                {
                    "id": airtable_record_id,
                    "fields": {
                        "Status": new_status
                    }
                }
            ]
        }

        try:
            response = requests.patch(self.base_url, headers=self.headers, json=update_data)
            self._handle_request_error(response, f"update_lead_status for record {airtable_record_id}")
            logging.info(f"Successfully updated status for Lead {airtable_record_id} to {new_status}.")
            return True
        
        except requests.exceptions.RequestException:
            # Error already logged
            return False