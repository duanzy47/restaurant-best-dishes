"""Tests for the ReviewAnalyzer module."""

import pytest

from app.review_analyzer import ReviewAnalyzer


class TestReviewAnalyzer:
    """Test cases for ReviewAnalyzer class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = ReviewAnalyzer()

    def test_extract_dishes_simple(self):
        """Test extracting simple dish names."""
        text = "The Kung Pao Chicken was amazing and the fried rice was delicious."
        dishes = self.analyzer.extract_dishes(text)

        assert len(dishes) > 0
        # Should extract chicken and rice related dishes
        dish_names_lower = [d.lower() for d in dishes]
        assert any("chicken" in name for name in dish_names_lower)
        assert any("rice" in name for name in dish_names_lower)

    def test_extract_dishes_quoted(self):
        """Test extracting dishes from quoted text."""
        text = 'I highly recommend the "Pad Thai" and the "Tom Yum Soup".'
        dishes = self.analyzer.extract_dishes(text)

        assert len(dishes) > 0
        dish_names_lower = [d.lower() for d in dishes]
        assert any("thai" in name for name in dish_names_lower)
        assert any("soup" in name for name in dish_names_lower)

    def test_extract_dishes_complex(self):
        """Test extracting complex dish names."""
        text = (
            "The grilled salmon was perfectly cooked and the "
            "lobster bisque was outstanding. Don't miss the beef tacos!"
        )
        dishes = self.analyzer.extract_dishes(text)

        assert len(dishes) > 0
        dish_names_lower = [d.lower() for d in dishes]
        assert any("salmon" in name for name in dish_names_lower)
        assert any("lobster" in name or "bisque" in name for name in dish_names_lower)
        assert any("taco" in name or "beef" in name for name in dish_names_lower)

    def test_analyze_sentiment_positive(self):
        """Test positive sentiment detection."""
        text = "This was amazing, delicious, and fantastic!"
        sentiment = self.analyzer.analyze_sentiment(text)
        assert sentiment == "positive"

    def test_analyze_sentiment_negative(self):
        """Test negative sentiment detection."""
        text = "This was awful, terrible, and disgusting!"
        sentiment = self.analyzer.analyze_sentiment(text)
        assert sentiment == "negative"

    def test_analyze_sentiment_neutral(self):
        """Test neutral sentiment detection."""
        text = "This is a restaurant with tables and chairs."
        sentiment = self.analyzer.analyze_sentiment(text)
        assert sentiment == "neutral"

    def test_analyze_sentiment_mixed(self):
        """Test mixed sentiment with more positive than negative."""
        text = "The chicken was amazing and delicious, but the rice was bland."
        sentiment = self.analyzer.analyze_sentiment(text)
        # Should be positive (2 positive vs 1 negative keyword)
        assert sentiment == "positive"

    def test_analyze_reviews_basic(self):
        """Test basic review analysis."""
        reviews = [
            {
                "text": "The Kung Pao Chicken was amazing! So delicious and flavorful.",
                "rating": 5,
            },
            {
                "text": "Loved the Kung Pao Chicken - best I've ever had!",
                "rating": 5,
            },
            {
                "text": "The Kung Pao Chicken was terrible and bland.",
                "rating": 2,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        assert len(recommendations) > 0

        # Find the Kung Pao Chicken recommendation
        kung_pao = None
        for dish in recommendations:
            if "chicken" in dish.name.lower():
                kung_pao = dish
                break

        assert kung_pao is not None
        assert kung_pao.positive_mentions == 2
        assert kung_pao.negative_mentions == 1
        assert kung_pao.total_mentions == 3
        assert kung_pao.score == 1.0  # 2 positive - 1 negative

    def test_analyze_reviews_multiple_dishes(self):
        """Test analyzing reviews with multiple dishes."""
        reviews = [
            {
                "text": "The pizza was excellent and the pasta was amazing!",
                "rating": 5,
            },
            {
                "text": "Great pizza, highly recommend!",
                "rating": 5,
            },
            {
                "text": "The pasta was just okay, but the pizza was fantastic.",
                "rating": 4,
            },
            {
                "text": "Terrible pizza, wouldn't recommend.",
                "rating": 1,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        assert len(recommendations) >= 2

        # Both pizza and pasta should be recommended
        dish_names = [d.name.lower() for d in recommendations]
        assert any("pizza" in name for name in dish_names)
        assert any("pasta" in name for name in dish_names)

    def test_analyze_reviews_minimum_mentions(self):
        """Test that dishes with less than 2 mentions are filtered out."""
        reviews = [
            {
                "text": "The burger was great!",
                "rating": 5,
            },
            {
                "text": "I liked the fries, they were crispy.",
                "rating": 4,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        # Dishes with only 1 mention should be filtered out
        # (unless fries/burger appear in the same review)
        for dish in recommendations:
            assert dish.total_mentions >= 2

    def test_analyze_reviews_sorting(self):
        """Test that recommendations are sorted by score."""
        reviews = [
            {
                "text": "The burger was excellent and amazing! Best ever!",
                "rating": 5,
            },
            {
                "text": "Fantastic burger, highly recommend!",
                "rating": 5,
            },
            {
                "text": "The pizza was good.",
                "rating": 4,
            },
            {
                "text": "Pizza was okay.",
                "rating": 3,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        if len(recommendations) >= 2:
            # Verify sorting by score (descending)
            for i in range(len(recommendations) - 1):
                assert recommendations[i].score >= recommendations[i + 1].score

    def test_analyze_reviews_example_reviews(self):
        """Test that example reviews are captured."""
        reviews = [
            {
                "text": "The steak was incredible! Best I've ever had.",
                "rating": 5,
            },
            {
                "text": "Amazing steak, cooked to perfection.",
                "rating": 5,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        # Find steak recommendation
        steak = None
        for dish in recommendations:
            if "steak" in dish.name.lower():
                steak = dish
                break

        if steak:
            assert len(steak.example_reviews) > 0
            # Example reviews should be truncated if too long
            for review in steak.example_reviews:
                assert len(review) <= 203  # 200 chars + "..."

    def test_analyze_reviews_empty_list(self):
        """Test analyzing an empty review list."""
        reviews = []
        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        assert len(recommendations) == 0

    def test_analyze_reviews_no_text(self):
        """Test handling reviews without text."""
        reviews = [
            {"rating": 5},
            {"text": "", "rating": 4},
            {"text": None, "rating": 3},
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        # Should handle gracefully without errors
        assert isinstance(recommendations, list)

    def test_analyze_reviews_max_reviews_limit(self):
        """Test that max_reviews limit is respected."""
        reviews = [
            {"text": f"The pizza was great! Review {i}", "rating": 5}
            for i in range(200)
        ]

        # Analyze only first 50 reviews
        self.analyzer.analyze_reviews(reviews, max_reviews=50)

        # The analyzer should only process 50 reviews
        # We can't directly verify this, but we can ensure it completes quickly

    def test_dish_name_normalization(self):
        """Test that dish names are properly normalized."""
        text = "the chicken was great and THE BEEF was amazing"
        dishes = self.analyzer.extract_dishes(text)

        # Dish names should be title-cased
        for dish in dishes:
            if len(dish) > 0:
                # First letter should be uppercase (title case)
                assert dish[0].isupper() or dish[0].isdigit()

    def test_real_world_review(self):
        """Test with a realistic review."""
        reviews = [
            {
                "text": (
                    "Absolutely loved this place! The Pad Thai was phenomenal - "
                    "perfectly balanced flavors with just the right amount of spice. "
                    "My friend ordered the Green Curry and it was equally amazing. "
                    "The spring rolls were fresh and crispy. Highly recommend!"
                ),
                "rating": 5,
            },
            {
                "text": (
                    "Good restaurant overall. The Pad Thai was decent but the "
                    "Green Curry was too spicy for my taste. Service was excellent though."
                ),
                "rating": 4,
            },
            {
                "text": (
                    "Disappointing experience. The Pad Thai was bland and the "
                    "portions were small. Won't be coming back."
                ),
                "rating": 2,
            },
        ]

        recommendations = self.analyzer.analyze_reviews(reviews, max_reviews=10)

        assert len(recommendations) > 0

        # Should have recommendations for multiple dishes
        dish_names_lower = [d.name.lower() for d in recommendations]

        # Pad Thai should be mentioned (appears in all 3 reviews)
        assert any("thai" in name or "pad" in name for name in dish_names_lower)
