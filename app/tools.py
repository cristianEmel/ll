"""External API integration tools for retrieving customer information."""

import logging
from typing import Any, Dict, List

import requests

from app.utils.exceptions import ExternalAPIError

logger = logging.getLogger(__name__)


class InfoRetriever:

    def __init__(self, url: str, token: str) -> None:
        self.url = url
        self.token = token
        self.headers = {
            "Authorization": self.token,
            "Content-Type": "application/json",
        }

    def get_balance(self, customer: int) -> Dict[str, Any]:
        try:
            api_url = f"{self.url}/api/v1/account-statement/?customer={customer}"
            response = requests.get(api_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return {"balance": data["data"][-1]["balance"]}
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching balance for customer {customer}: {e}")
            raise ExternalAPIError(
                f"Failed to retrieve balance: {str(e)}",
                status_code=getattr(e.response, "status_code", None),
            ) from e

    def get_unpaid_bills(self, customer: int) -> List[Dict[str, Any]]:
        try:
            api_url = f"{self.url}/api/v1/invoice/?customer={customer}"
            response = requests.get(api_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            results = response.json().get("data", [])
            results = [
                {"pending_to_pay": result["pending_to_pay"], "number": result["number"]}
                for result in results
                if result["status"] in [2, 3]
            ]
            return {"unpaid_bills": results}
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching unpaid bills for customer {customer}: {e}")
            # Return empty list as fallback
            return []

    def get_last_bill(self, customer: int) -> Dict[str, Any]:
        try:
            api_url = f"{self.url}/api/v1/invoice/?customer={customer}"
            response = requests.get(api_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            result = response.json().get("data", [])[-1]
            return {
                "last_bill": {
                    "pending_to_pay": result["pending_to_pay"],
                    "number": result["number"],
                }
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching last bill for customer {customer}: {e}")
            return {}

    def get_plans(self, customer_type: int) -> List[Dict[str, Any]]:
        try:
            type_plan = 1 if customer_type == 1 else 2
            api_url = f"{self.url}/api/v1/plans/?status=1&type_plan={type_plan}"
            response = requests.get(api_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            plans = [
                {
                    "commercial_name": plan["commercial_name"],
                    "price": plan["price"],
                    "mbps_down": plan["mbps_down"],
                    "mbps_up": plan["mbps_up"],
                    "installation_cost": plan["installation_cost"],
                }
                for plan in response.json().get("data", [])
            ]
            return {"plans": plans}
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching plans for customer type {customer_type}: {e}")
            raise ExternalAPIError(
                f"Failed to retrieve plans: {str(e)}",
                status_code=getattr(e.response, "status_code", None),
            ) from e
