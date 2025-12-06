"""Review analyzer for extracting and scoring dish recommendations."""

import logging
import re
from collections import defaultdict
from typing import Any, Dict, List

from app.models import DishRecommendation

logger = logging.getLogger(__name__)


class ReviewAnalyzer:
    """Analyzes restaurant reviews to recommend dishes based on sentiment."""

    # Positive sentiment keywords
    POSITIVE_KEYWORDS = {
        "amazing",
        "delicious",
        "tasty",
        "excellent",
        "fantastic",
        "wonderful",
        "great",
        "perfect",
        "best",
        "love",
        "loved",
        "incredible",
        "outstanding",
        "superb",
        "delightful",
        "yummy",
        "flavorful",
        "fresh",
        "tender",
        "juicy",
        "crispy",
        "savory",
        "recommend",
        "recommended",
        "favorite",
        "must-try",
        "heavenly",
        "divine",
    }

    # Negative sentiment keywords
    NEGATIVE_KEYWORDS = {
        "bad",
        "awful",
        "terrible",
        "horrible",
        "disgusting",
        "bland",
        "tasteless",
        "disappointing",
        "poor",
        "worst",
        "hate",
        "hated",
        "nasty",
        "gross",
        "overcooked",
        "undercooked",
        "cold",
        "soggy",
        "dry",
        "burnt",
        "stale",
        "salty",
        "greasy",
        "avoid",
        "waste",
        "mediocre",
        "unpleasant",
    }

    # Common food-related patterns to identify dish names
    FOOD_PATTERNS = [
        # Specific dish name patterns
        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:\s+(?:chicken|beef|pork|fish|shrimp|lamb|tofu|rice|noodles|soup|salad|sandwich|burger|pizza|pasta|curry|steak)))\b",
        # Quoted dishes
        r'"([^"]+(?:chicken|beef|pork|fish|shrimp|lamb|tofu|rice|noodles|soup|salad|sandwich|burger|pizza|pasta|curry|steak)[^"]*)"',
        r"'([^']+(?:chicken|beef|pork|fish|shrimp|lamb|tofu|rice|noodles|soup|salad|sandwich|burger|pizza|pasta|curry|steak)[^']*)'",
        # "the X" pattern
        r"\bthe\s+([a-z]+(?:\s+[a-z]+)*(?:\s+(?:chicken|beef|pork|fish|shrimp|lamb|tofu|rice|noodles|soup|salad|sandwich|burger|pizza|pasta|curry|steak)))\b",
    ]

    # Common dish keywords to look for
    DISH_KEYWORDS = {
        "chicken",
        "beef",
        "pork",
        "fish",
        "shrimp",
        "prawns",
        "lamb",
        "tofu",
        "rice",
        "noodles",
        "soup",
        "salad",
        "sandwich",
        "burger",
        "pizza",
        "pasta",
        "curry",
        "steak",
        "wings",
        "ribs",
        "tacos",
        "burritos",
        "sushi",
        "ramen",
        "pho",
        "pad thai",
        "fried rice",
        "dumplings",
        "spring rolls",
        "egg rolls",
        "tempura",
        "teriyaki",
        "tikka masala",
        "biryani",
        "kebab",
        "falafel",
        "gyro",
        "enchiladas",
        "quesadillas",
        "nachos",
        "lasagna",
        "ravioli",
        "risotto",
        "paella",
        "ceviche",
        "fajitas",
        "meatballs",
        "meatloaf",
        "pot roast",
        "pulled pork",
        "brisket",
        "salmon",
        "tuna",
        "cod",
        "lobster",
        "crab",
        "oysters",
        "scallops",
        "calamari",
        "clams",
        "mussels",
    }

    def __init__(self):
        """Initialize the ReviewAnalyzer."""
        self.dish_data: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "positive_mentions": 0,
                "negative_mentions": 0,
                "total_mentions": 0,
                "example_reviews": [],
            }
        )

    def extract_dishes(self, text: str) -> List[str]:
        """Extract potential dish names from review text.

        Args:
            text: Review text.

        Returns:
            List of extracted dish names.
        """
        dishes = []
        text_lower = text.lower()

        # Try pattern matching first
        for pattern in self.FOOD_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dishes.extend(matches)

        # Look for dish keywords with context
        for keyword in self.DISH_KEYWORDS:
            # Find keyword with surrounding context (up to 3 words before)
            pattern = r"\b(\w+(?:\s+\w+){0,2}\s+" + re.escape(keyword) + r")\b"
            matches = re.findall(pattern, text_lower)
            dishes.extend(matches)

            # Also add the keyword itself if found
            if keyword in text_lower:
                dishes.append(keyword)

        # Clean and normalize dish names
        cleaned_dishes = []
        for dish in dishes:
            dish = dish.strip().strip('"').strip("'")
            # Remove common non-dish words
            dish = re.sub(
                r"\b(the|this|that|these|those|very|really|so|too)\s+",
                "",
                dish,
                flags=re.IGNORECASE,
            )
            if len(dish) > 2:  # Filter out very short matches
                cleaned_dishes.append(dish.title())

        return cleaned_dishes

    def analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment of text based on keywords.

        Args:
            text: Text to analyze.

        Returns:
            Sentiment classification: "positive", "negative", or "neutral".
        """
        text_lower = text.lower()
        words = set(re.findall(r"\b\w+\b", text_lower))

        positive_count = len(words & self.POSITIVE_KEYWORDS)
        negative_count = len(words & self.NEGATIVE_KEYWORDS)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    def analyze_reviews(
        self, reviews: List[Dict[str, Any]], max_reviews: int = 100
    ) -> List[DishRecommendation]:
        """Analyze reviews to extract and score dish recommendations.

        Args:
            reviews: List of review dictionaries from Google Places API.
            max_reviews: Maximum number of reviews to analyze.

        Returns:
            List of DishRecommendation objects sorted by score (descending).
        """
        logger.info(f"Analyzing {min(len(reviews), max_reviews)} reviews")

        # Reset dish data for new analysis
        self.dish_data = defaultdict(
            lambda: {
                "positive_mentions": 0,
                "negative_mentions": 0,
                "total_mentions": 0,
                "example_reviews": [],
            }
        )

        # Process reviews
        for review in reviews[:max_reviews]:
            text = review.get("text", "")
            if not text:
                continue

            # Extract dishes mentioned in review
            dishes = self.extract_dishes(text)
            if not dishes:
                continue

            # Analyze sentiment of the review
            sentiment = self.analyze_sentiment(text)

            # Update dish data
            for dish in set(dishes):  # Use set to avoid counting duplicates per review
                dish_info = self.dish_data[dish]
                dish_info["total_mentions"] += 1

                if sentiment == "positive":
                    dish_info["positive_mentions"] += 1
                elif sentiment == "negative":
                    dish_info["negative_mentions"] += 1

                # Store example review (keep up to 3)
                if len(dish_info["example_reviews"]) < 3:
                    # Truncate long reviews
                    truncated_text = (
                        text[:200] + "..." if len(text) > 200 else text
                    )
                    dish_info["example_reviews"].append(truncated_text)

        # Convert to DishRecommendation objects
        recommendations = []
        for dish_name, data in self.dish_data.items():
            # Calculate score: positive - negative, with a minimum of 2 mentions
            if data["total_mentions"] >= 2:
                score = data["positive_mentions"] - data["negative_mentions"]
                recommendations.append(
                    DishRecommendation(
                        name=dish_name,
                        positive_mentions=data["positive_mentions"],
                        negative_mentions=data["negative_mentions"],
                        total_mentions=data["total_mentions"],
                        score=float(score),
                        example_reviews=data["example_reviews"],
                    )
                )

        # Sort by score (descending), then by total mentions
        recommendations.sort(
            key=lambda x: (x.score, x.total_mentions), reverse=True
        )

        logger.info(f"Found {len(recommendations)} dish recommendations")
        return recommendations
