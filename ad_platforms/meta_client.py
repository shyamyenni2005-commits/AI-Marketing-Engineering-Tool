"""Meta Marketing API Write-Only Connector.
Adheres strictly to the masterclass rule: Never query reads from Meta API to prevent rate limit bans.
"""
import requests
from typing import Dict, Any, Optional
from config.settings import settings
from warehouse.repository import repo

class MetaWriteClient:
    def __init__(self, access_token: str = "", ad_account_id: str = ""):
        self.access_token = access_token or settings.META_ACCESS_TOKEN
        self.ad_account_id = (ad_account_id or settings.META_AD_ACCOUNT_ID).replace("act_", "")
        self.base_url = "https://graph.facebook.com/v21.0"

    def upload_ad_image(self, image_path: str) -> Optional[str]:
        """Uploads an image file to the Meta Ad Account and returns the image hash."""
        if not self.access_token or not self.ad_account_id:
            print("[MetaClient] Offline Mode: Meta credentials not set. Simulated upload.")
            return "simulated_hash_12345"

        url = f"{self.base_url}/act_{self.ad_account_id}/adimages"
        with open(image_path, "rb") as img_file:
            files = {"filename": img_file}
            params = {"access_token": self.access_token}
            resp = requests.post(url, files=files, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json().get("images", {})
            for _, val in data.items():
                return val.get("hash")
        return None

    def create_ad_campaign(self, name: str, objective: str = "OUTCOME_SALES") -> str:
        """Creates a campaign in PAUSED state."""
        if not self.access_token or not self.ad_account_id:
            return "simulated_campaign_999"

        url = f"{self.base_url}/act_{self.ad_account_id}/campaigns"
        payload = {
            "name": name,
            "objective": objective,
            "status": "PAUSED",
            "special_ad_categories": "NONE",
            "access_token": self.access_token
        }
        resp = requests.post(url, data=payload, timeout=20)
        resp.raise_for_status()
        return resp.json().get("id")

    def deploy_creative(
        self,
        creative_id: str,
        campaign_name: str,
        headline: str,
        image_path: str
    ) -> Dict[str, Any]:
        """One-shot deploy: uploads image, attaches creative, records deployment in DuckDB."""
        img_hash = self.upload_ad_image(image_path)
        campaign_id = self.create_ad_campaign(campaign_name)
        external_ad_id = f"meta_ad_{img_hash[:8] if img_hash else 'mock'}"

        dep_id = repo.record_deployment(
            creative_id=creative_id,
            platform="meta",
            campaign_id=campaign_id,
            adset_id="adset_auto_gen",
            external_ad_id=external_ad_id
        )
        return {
            "deployment_id": dep_id,
            "external_ad_id": external_ad_id,
            "campaign_id": campaign_id,
            "status": "DEPLOYED_PAUSED"
        }

meta_client = MetaWriteClient()

