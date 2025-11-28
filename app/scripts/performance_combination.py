import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple

import pandas as pd
import psycopg2
import requests
from dotenv import load_dotenv

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

load_dotenv()

# Configuration
API_BASE_URL = "http://localhost:8003"
CONVERSATION_ID = 26
# CSV file path relative to project root
CSV_FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "app/data/example_data.csv"
)
SAMPLES_PER_TYPE = 5
MAX_WORKERS = 10

# Database configuration
DB_HOST = "localhost"
DB_PORT = "5432"
DB_USER = "user"
DB_PASSWORD = "password"
DB_NAME = "chatdb"

# Model configuration - list of model names
MODEL_CONFIG = ["llama-3.3-70b-versatile", "gemini-2.0-flash-001", "gpt-4.1-nano"]


# Generate all combinations of 3 models
# Order doesn't matter, same model can't appear twice in same combination
# MODEL_COMBINATIONS = list(itertools.combinations(MODEL_CONFIG, 3))
MODEL_COMBINATIONS = [
    ("llama-3.3-70b-versatile", "gemini-2.0-flash-001", "gpt-4.1-nano"),
    # ("Qwen/Qwen2.5-72B-Instruct", "qwen/qwen3-coder-480b-a35b-instruct", "gpt-4o-mini"),
]


def load_test_dataset(csv_path: str, samples_per_type: int = 5) -> List[Dict[str, str]]:
    """
    Load CSV file and create test dataset with random samples per type.

    Args:
        csv_path: Path to the CSV file
        samples_per_type: Number of random samples to select per type

    Returns:
        List of dictionaries with 'text' and 'expected_type' keys
    """
    try:
        df = pd.read_csv(csv_path, delimiter=";")

        # Group by type and select random samples
        test_data = []
        for type_name, group in df.groupby("type"):
            # Select random samples
            if len(group) >= samples_per_type:
                sampled = group.sample(n=samples_per_type)
            else:
                sampled = group

            for _, row in sampled.iterrows():
                test_data.append({"text": row["text"], "expected_type": row["type"]})
        return test_data
    except Exception as e:
        logger.error(f"Error loading CSV file: {e}")
        raise


def test_api_call(text: str, conversation_id: int) -> Tuple[str, bool, float]:
    """
    Make API call to conversation endpoint and extract response.

    Args:
        text: Message text to send
        conversation_id: Conversation ID to use

    Returns:
        Tuple of (response_category, success_flag, response_time)
    """
    start_time = time.time()
    try:
        url = f"{API_BASE_URL}/chat/{conversation_id}/conversation"
        payload = {"message": text}

        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()

        response_time = time.time() - start_time

        data = response.json()
        category = data.get("response", "").lower()
        return category, True, response_time
    except requests.exceptions.RequestException as e:
        logger.error(f"API call failed for text '{text[:50]}...': {e}")
        return "", False, time.time() - start_time
    except Exception as e:
        logger.error(f"Unexpected error in API call: {e}")
        return "", False, time.time() - start_time


def update_model_name(model_id: int, model_name: str, is_thinking: bool):
    """
    Update model name and thinking capability in database using psycopg2.

    Args:
        model_id: ID of the model to update
        model_name: New model name
        is_thinking: Whether the model has thinking capability enabled
    """
    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
        cur = conn.cursor()

        # Update model name and is_thinking in public.models table
        cur.execute(
            "UPDATE public.models SET name = %s, is_thinking = %s WHERE id = %s",
            (model_name, is_thinking, model_id),
        )

        conn.commit()
        cur.close()
    except Exception as e:
        logger.error(f"Error updating model name: {e}")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def process_test_item(item: Dict[str, str], conversation_id: int) -> Dict:
    """
    Process a single test item and return result metrics.

    Args:
        item: Dictionary with 'text' and 'expected_type' keys
        conversation_id: Conversation ID to use for API call

    Returns:
        Dictionary with result metrics for this item
    """
    text = item["text"]
    expected_type = item["expected_type"]

    category, success, response_time = test_api_call(text, conversation_id)

    result = {
        "expected_type": expected_type,
        "response_time": response_time if response_time > 0 else None,
        "is_correct": False,
    }

    if success:
        result["is_correct"] = category == expected_type
    return result


def test_model_performance(
    model_triplet: Tuple[str, str, str], test_data: List[Dict[str, str]]
) -> Dict:
    """
    Test a triplet of models' performance against the test dataset.

    Args:
        model_triplet: Tuple of three model names (model1, model2, model3)
        test_data: List of test items with text and expected_type

    Returns:
        Dictionary with performance metrics
    """
    model1, model2, model3 = model_triplet

    # Update model names in database before testing
    # Update model ID 1, 2, and 3 with the three models
    update_model_name(1, model1, False)
    update_model_name(2, model2, False)
    update_model_name(3, model3, False)

    # Join model names with "--" separator
    combined_model_name = f"{model1}--{model2}--{model3}"

    # Initialize results structure
    results = {
        "model_name": combined_model_name,
        "total_tests": 0,
        "correct": 0,
        "response_times": [],
    }

    # Process test items in parallel
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all test items to the executor
        future_to_item = {
            executor.submit(process_test_item, item, CONVERSATION_ID): item
            for item in test_data
        }

        # Collect results as they complete
        for future in as_completed(future_to_item):
            item_result = future.result()

            # Update counters
            results["total_tests"] += 1
            if item_result["is_correct"]:
                results["correct"] += 1
            results["response_times"].append(item_result["response_time"])

    # Calculate average response time
    results["average_time"] = sum(results["response_times"]) / len(
        results["response_times"]
    )

    # Calculate general accuracy (overall)
    results["general_average"] = (results["correct"] / results["total_tests"]) * 100
    logger.error(
        f"-----Results: {results["correct"]} / {results["total_tests"]} = {results["general_average"]}"
    )

    return results


def main():
    """Main function to run performance tests for model combinations."""
    # Load test dataset
    try:
        test_data = load_test_dataset(CSV_FILE_PATH, SAMPLES_PER_TYPE)
        if not test_data:
            logger.error("No test data loaded. Exiting.")
            return
    except Exception as e:
        logger.error(f"Failed to load test dataset: {e}")
        return

    all_results = []

    try:
        # Test each model combination
        for model_triplet in MODEL_COMBINATIONS:
            try:
                result = test_model_performance(model_triplet, test_data)
                all_results.append(result)
                combined_name = "--".join(model_triplet)
                logger.error("-------------------------------")
                logger.error(f"Model combination: {combined_name}")
            except Exception as e:
                combined_name = "--".join(model_triplet)
                logger.error(f"Error testing model combination {combined_name}: {e}")
                all_results.append(
                    {
                        "model_name": combined_name,
                        "average_time": 0.0,
                        "general_average": 0.0,
                    }
                )

        # Save results to CSV
        try:
            # Prepare data for CSV export
            csv_data = []
            for result in all_results:
                model_name = result.get("model_name", "")

                csv_row = {
                    "model_name": model_name,
                    "average_time": result.get("average_time", 0.0),
                    "general_average": result.get("general_average", 0.0),
                }
                csv_data.append(csv_row)

            results_df = pd.DataFrame(csv_data)
            output_file = "performance_results_join.csv"
            results_df.to_csv(output_file, index=False)
        except Exception as e:
            logger.error(f"Could not save results to CSV: {e}")

    finally:
        pass


if __name__ == "__main__":
    main()
