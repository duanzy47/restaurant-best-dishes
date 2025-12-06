"""Pydantic models for API request/response validation."""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class RecommendDishesRequest(BaseModel):
    """Request model for dish recommendation endpoint."""

    google_maps_url: Optional[str] = Field(
        None,
        description="Google Maps restaurant URL",
        examples=["https://maps.google.com/maps?cid=12345"],
    )
    place_id: Optional[str] = Field(
        None,
        description="Google Places place_id",
        examples=["ChIJN1t_tDeuEmsRUsoyG83frY4"],
    )
    max_reviews: int = Field(
        100,
        ge=1,
        le=500,
        description="Maximum number of reviews to analyze",
    )

    @field_validator("google_maps_url", "place_id")
    @classmethod
    def check_at_least_one_identifier(cls, v: Optional[str], info) -> Optional[str]:
        """Validate that at least one identifier is provided."""
        return v

    def model_post_init(self, __context) -> None:
        """Post-initialization validation."""
        if not self.google_maps_url and not self.place_id:
            raise ValueError(
                "At least one of 'google_maps_url' or 'place_id' must be provided"
            )


class RestaurantInfo(BaseModel):
    """Restaurant basic information."""

    name: str
    place_id: str
    address: Optional[str] = None
    rating: Optional[float] = None
    total_ratings: Optional[int] = None
    phone_number: Optional[str] = None
    website: Optional[str] = None
    price_level: Optional[int] = None


class DishRecommendation(BaseModel):
    """Recommended dish with sentiment analysis."""

    name: str
    positive_mentions: int
    negative_mentions: int
    total_mentions: int
    score: float
    example_reviews: List[str] = Field(
        default_factory=list,
        description="Sample reviews mentioning this dish",
    )


class RecommendDishesResponse(BaseModel):
    """Response model for dish recommendation endpoint."""

    restaurant: RestaurantInfo
    dishes: List[DishRecommendation] = Field(
        default_factory=list,
        description="Recommended dishes sorted by score (descending)",
    )
    total_reviews_analyzed: int


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str
    detail: Optional[str] = None
