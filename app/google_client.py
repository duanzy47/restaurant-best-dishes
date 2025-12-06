"""Google Places API client for fetching restaurant data and reviews."""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

import googlemaps
from googlemaps.exceptions import ApiError, HTTPError, Timeout, TransportError

from app.models import RestaurantInfo

logger = logging.getLogger(__name__)


class GooglePlacesClient:
    """Client for interacting with Google Places API."""

    def __init__(self, api_key: str):
        """Initialize Google Places client.

        Args:
            api_key: Google Places API key.
        """
        self.client = googlemaps.Client(key=api_key)

    def extract_place_id_from_url(self, url: str) -> str:
        """Extract place_id from a Google Maps URL.

        Supports multiple URL formats:
        - https://maps.google.com/maps?cid=12345
        - https://www.google.com/maps/place/...
        - https://goo.gl/maps/...

        Args:
            url: Google Maps URL.

        Returns:
            Extracted place_id.

        Raises:
            ValueError: If place_id cannot be extracted from URL.
        """
        logger.info(f"Extracting place_id from URL: {url}")

        # Try to extract from query parameters
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)

        # Check for cid parameter (place ID in numeric format)
        if "cid" in query_params:
            cid = query_params["cid"][0]
            logger.info(f"Found cid: {cid}")
            # Use find_place to get the actual place_id from cid
            try:
                result = self.client.find_place(
                    input=cid,
                    input_type="textquery",
                    fields=["place_id"],
                )
                if result and "candidates" in result and result["candidates"]:
                    place_id = result["candidates"][0]["place_id"]
                    logger.info(f"Resolved place_id from cid: {place_id}")
                    return place_id
            except Exception as e:
                logger.warning(f"Failed to resolve cid to place_id: {e}")

        # Check for place_id in query parameters
        if "place_id" in query_params:
            place_id = query_params["place_id"][0]
            logger.info(f"Found place_id in URL: {place_id}")
            return place_id

        # Try to extract place name from URL path for /maps/place/ URLs
        place_match = re.search(r"/maps/place/([^/]+)", url)
        if place_match:
            place_name = place_match.group(1).replace("+", " ")
            logger.info(f"Extracted place name from URL: {place_name}")

            # Use find_place API to get place_id
            try:
                result = self.client.find_place(
                    input=place_name,
                    input_type="textquery",
                    fields=["place_id", "name"],
                )
                if result and "candidates" in result and result["candidates"]:
                    place_id = result["candidates"][0]["place_id"]
                    logger.info(f"Found place_id via find_place: {place_id}")
                    return place_id
            except Exception as e:
                logger.error(f"Error using find_place API: {e}")
                raise ValueError(f"Failed to resolve place from URL: {e}")

        raise ValueError(
            "Could not extract place_id from URL. "
            "Please provide a valid Google Maps URL or use place_id directly."
        )

    def get_restaurant_details(
        self, place_id: str
    ) -> Tuple[RestaurantInfo, List[Dict[str, Any]]]:
        """Fetch restaurant details and reviews.

        Args:
            place_id: Google Places place_id.

        Returns:
            Tuple of (RestaurantInfo, list of reviews).

        Raises:
            ValueError: If place details cannot be fetched.
            ApiError: If Google API returns an error.
        """
        logger.info(f"Fetching details for place_id: {place_id}")

        try:
            # Fetch place details with reviews
            result = self.client.place(
                place_id=place_id,
                fields=[
                    "name",
                    "place_id",
                    "formatted_address",
                    "rating",
                    "user_ratings_total",
                    "formatted_phone_number",
                    "website",
                    "price_level",
                    "reviews",
                ],
            )

            if not result or "result" not in result:
                raise ValueError(f"No details found for place_id: {place_id}")

            place_data = result["result"]

            # Create RestaurantInfo
            restaurant_info = RestaurantInfo(
                name=place_data.get("name", "Unknown"),
                place_id=place_id,
                address=place_data.get("formatted_address"),
                rating=place_data.get("rating"),
                total_ratings=place_data.get("user_ratings_total"),
                phone_number=place_data.get("formatted_phone_number"),
                website=place_data.get("website"),
                price_level=place_data.get("price_level"),
            )

            # Extract reviews
            reviews = place_data.get("reviews", [])
            logger.info(
                f"Fetched {len(reviews)} reviews for {restaurant_info.name}"
            )

            return restaurant_info, reviews

        except (ApiError, HTTPError, Timeout, TransportError) as e:
            logger.error(f"Google API error: {e}")
            raise ValueError(f"Failed to fetch restaurant details: {e}")
        except Exception as e:
            logger.error(f"Unexpected error fetching restaurant details: {e}")
            raise ValueError(f"Failed to fetch restaurant details: {e}")

    def get_place_id(self, url: Optional[str], place_id: Optional[str]) -> str:
        """Get place_id from either URL or direct place_id.

        Args:
            url: Google Maps URL (optional).
            place_id: Direct place_id (optional).

        Returns:
            Validated place_id.

        Raises:
            ValueError: If neither URL nor place_id is provided, or if extraction fails.
        """
        if place_id:
            logger.info(f"Using provided place_id: {place_id}")
            return place_id

        if url:
            return self.extract_place_id_from_url(url)

        raise ValueError("Either google_maps_url or place_id must be provided")
