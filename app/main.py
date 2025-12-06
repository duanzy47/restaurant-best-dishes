"""FastAPI application for restaurant dish recommendations."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.google_client import GooglePlacesClient
from app.models import (
    ErrorResponse,
    RecommendDishesRequest,
    RecommendDishesResponse,
)
from app.review_analyzer import ReviewAnalyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# Application state
class AppState:
    """Application state container."""

    settings: Settings
    google_client: GooglePlacesClient


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Restaurant Dish Recommender service")

    try:
        app_state.settings = get_settings()
        logger.info("Configuration loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        raise

    # Initialize Google Places client
    app_state.google_client = GooglePlacesClient(
        api_key=app_state.settings.google_places_api_key
    )
    logger.info("Google Places client initialized")

    yield

    # Shutdown
    logger.info("Shutting down Restaurant Dish Recommender service")


# Create FastAPI app
app = FastAPI(
    title="Restaurant Dish Recommender",
    description="Analyzes Google reviews to recommend the best dishes at a restaurant",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for web UI
try:
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
except RuntimeError:
    logger.warning("Static directory not found, web UI will not be available")


@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Restaurant Dish Recommender",
        "version": "1.0.0",
        "endpoints": {
            "recommend_dishes": "/recommend-dishes",
            "health": "/health",
            "web_ui": "/static/index.html",
        },
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "restaurant-dish-recommender"}


@app.post(
    "/recommend-dishes",
    response_model=RecommendDishesResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def recommend_dishes(request: RecommendDishesRequest):
    """Recommend dishes based on Google reviews analysis.

    Args:
        request: Request containing Google Maps URL or place_id.

    Returns:
        RecommendDishesResponse with restaurant info and dish recommendations.

    Raises:
        HTTPException: If request is invalid or processing fails.
    """
    logger.info(
        f"Received recommendation request: url={request.google_maps_url}, "
        f"place_id={request.place_id}, max_reviews={request.max_reviews}"
    )

    try:
        # Get place_id
        place_id = app_state.google_client.get_place_id(
            url=request.google_maps_url, place_id=request.place_id
        )
        logger.info(f"Using place_id: {place_id}")

        # Fetch restaurant details and reviews
        restaurant_info, reviews = app_state.google_client.get_restaurant_details(
            place_id
        )
        logger.info(
            f"Fetched {len(reviews)} reviews for {restaurant_info.name}"
        )

        if not reviews:
            logger.warning(f"No reviews found for {restaurant_info.name}")
            return RecommendDishesResponse(
                restaurant=restaurant_info,
                dishes=[],
                total_reviews_analyzed=0,
            )

        # Analyze reviews to extract dish recommendations
        analyzer = ReviewAnalyzer()
        dish_recommendations = analyzer.analyze_reviews(
            reviews, max_reviews=request.max_reviews
        )

        logger.info(
            f"Analysis complete: {len(dish_recommendations)} dishes recommended"
        )

        return RecommendDishesResponse(
            restaurant=restaurant_info,
            dishes=dish_recommendations,
            total_reviews_analyzed=min(len(reviews), request.max_reviews),
        )

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process request: {str(e)}",
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
