import logging
import os
import time
from collections import defaultdict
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
MODEL_ID_TO_UPDATE = 2
# CSV file path relative to project root
CSV_FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "combined_data.csv"
)
SAMPLES_PER_TYPE = 15
MAX_WORKERS = 10

# Database configuration
DB_HOST = "localhost"
DB_PORT = "5432"
DB_USER = "user"
DB_PASSWORD = "password"
DB_NAME = "chatdb"

# Model configuration with thinking capability
# "Sí" = Yes (has thinking), "No" = No thinking, "N/A" = treated as No
MODEL_CONFIG = {
    "Qwen/Qwen2.5-72B-Instruct": "No",
    "gpt-5-nano": "No",
    "gpt-4.1-nano": "No",
    "gemini-2.0-flash-001": "No",
    "deepseek-ai/DeepSeek-V3.2-Exp": "No",
    "meta-llama/Meta-Llama-3.1-70B-Instruct": "N/A",
    "meta-llama/Llama-4-Maverick-17B-128E-Instruct-FP8": "Sí",
    "Qwen/Qwen3-235B-A22B-Instruct-2507": "Sí",
    "gpt-4o-mini": "Sí",
    "llama-3.3-70b-versatile": "N/A",
    "deepseek-ai/DeepSeek-V3.1-Terminus": "Sí",
    "qwen/qwen3-coder-480b-a35b-instruct": "Sí",
    "gpt-4.1-mini": "No",
    "deepseek/deepseek-v3.1": "Sí",
    "gpt-5-mini": "Sí",
    "zai-org/glm-4.5": "N/A",
    "moonshotai/kimi-k2-instruct": "Sí",
    "gemini-2.5-flash": "No",
    "claude-haiku-4-5-20251001": "N/A",
    "o3": "Sí",
    "gpt-4.1": "No",
    "gpt-4o-2024-11-20": "Sí",
    "claude-3-7-sonnet-20250219": "Sí",
    "claude-sonnet-4-20250514": "Sí",
    "claude-sonnet-4-5-20250929": "N/A",
    "claude-opus-4-20250514": "N/A",
    "claude-opus-4-1-20250805": "Sí",
}

# Generate MODEL_NAMES list with (model_name, is_thinking) tuples
# For models with thinking="Sí": create two entries (False and True)
# For models with thinking="No" or "N/A": create one entry (False)
MODEL_NAMES = []
for model_name, thinking_capability in MODEL_CONFIG.items():
    # Map "N/A" to "No"
    if thinking_capability == "N/A":
        thinking_capability = "No"

    if thinking_capability == "Sí":
        # Create two test runs: one without thinking, one with thinking
        # MODEL_NAMES.append((model_name, False))
        MODEL_NAMES.append((model_name, True))
    else:
        # Create one test run without thinking
        MODEL_NAMES.append((model_name, False))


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
                sampled = group.sample(n=samples_per_type, random_state=42)
            else:
                sampled = group

            for _, row in sampled.iterrows():
                # Map 'final' to 'fin' to match API response format
                expected_type = "fin" if row["type"] == "final" else row["type"]
                test_data.append({"text": row["text"], "expected_type": expected_type})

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
        time.time()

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
        "success": success,
        "correct": False,
        "incorrect": False,
        "failed": not success,
    }

    if success:
        # Compare response with expected type
        if category == expected_type:
            result["correct"] = True
        else:
            result["incorrect"] = True

    return result


def test_model_performance(
    model_name: str, test_data: List[Dict[str, str]], is_thinking: bool
) -> Dict:
    """
    Test a single model's performance against the test dataset.

    Args:
        model_name: Name of the model to test
        test_data: List of test items with text and expected_type
        is_thinking: Whether thinking capability is enabled

    Returns:
        Dictionary with performance metrics
    """
    # Update model name and thinking capability in database before testing
    update_model_name(MODEL_ID_TO_UPDATE, model_name, is_thinking)

    # Initialize results structure
    results = {
        "model_name": model_name,
        "is_thinking": is_thinking,
        "total_tests": 0,
        "correct": 0,
        "incorrect": 0,
        "failed": 0,
        "response_times": [],
        "by_category": defaultdict(
            lambda: {"correct": 0, "incorrect": 0, "failed": 0, "total": 0}
        ),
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
            item = future_to_item[future]
            expected_type = item["expected_type"]

            try:
                item_result = future.result()

                # Update counters
                results["total_tests"] += 1
                results["by_category"][expected_type]["total"] += 1

                # Record response time
                if item_result["response_time"] is not None:
                    results["response_times"].append(item_result["response_time"])

                # Update success/failure counters
                if item_result["failed"]:
                    results["failed"] += 1
                    results["by_category"][expected_type]["failed"] += 1
                elif item_result["correct"]:
                    results["correct"] += 1
                    results["by_category"][expected_type]["correct"] += 1
                else:
                    results["incorrect"] += 1
                    results["by_category"][expected_type]["incorrect"] += 1

            except Exception as e:
                logger.error(
                    f"Error processing test item '{item.get('text', '')[:50]}...': {e}"
                )
                results["total_tests"] += 1
                results["by_category"][expected_type]["total"] += 1
                results["failed"] += 1
                results["by_category"][expected_type]["failed"] += 1

    # Calculate average response time
    if results["response_times"]:
        results["average_time"] = sum(results["response_times"]) / len(
            results["response_times"]
        )
    else:
        results["average_time"] = 0.0

    # Calculate general accuracy (overall)
    if results["total_tests"] > 0:
        results["general_average"] = (results["correct"] / results["total_tests"]) * 100
    else:
        results["general_average"] = 0.0

    # Calculate category-specific accuracies
    # Map expected_type keys to display names for CSV export
    category_map = {
        "fin": "final",  # API returns "fin" for final category
        "ultimaboleta": "ultimaboleta",
        "boletasimpagas": "boletasimpagas",
        "saldo": "saldo",
    }

    # Initialize all category averages to 0.0
    for display_name in ["final", "ultimaboleta", "boletasimpagas", "saldo"]:
        results[f"{display_name}_average"] = 0.0

    # Calculate accuracy for each category that exists in the results
    for category_key, display_name in category_map.items():
        cat_stats = results["by_category"].get(
            category_key, {"correct": 0, "incorrect": 0, "failed": 0, "total": 0}
        )
        total = cat_stats["total"]
        if total > 0:
            accuracy = (cat_stats["correct"] / total) * 100
        else:
            accuracy = 0.0
        results[f"{display_name}_average"] = accuracy

    return results


def main():
    """Main function to run performance tests."""
    # Load test dataset
    try:
        test_data = load_test_dataset(CSV_FILE_PATH, SAMPLES_PER_TYPE)
        if not test_data:
            logger.error("No test data loaded. Exiting.")
            return
    except Exception as e:
        logger.error(f"Failed to load test dataset: {e}")
        return

    # Create database session
    all_results = []

    try:
        # Test each model
        for model_name, is_thinking in MODEL_NAMES:
            try:
                result = test_model_performance(model_name, test_data, is_thinking)
                all_results.append(result)
                logger.error("-------------------------------")
                logger.error(f"Model {model_name} (thinking={is_thinking})")
            except Exception as e:
                logger.error(
                    f"Error testing model {model_name} (thinking={is_thinking}): {e}"
                )
                all_results.append(
                    {
                        "model_name": model_name,
                        "is_thinking": is_thinking,
                        "average_time": 0.0,
                        "general_average": 0.0,
                        "final_average": 0.0,
                        "ultimaboleta_average": 0.0,
                        "boletasimpagas_average": 0.0,
                        "saldo_average": 0.0,
                    }
                )

        # Save results to CSV
        try:
            # Prepare data for CSV export
            csv_data = []
            for result in all_results:
                model_name = result.get("model_name", "")
                is_thinking = result.get("is_thinking", False)

                # Format model name: add "_thinking" suffix if thinking is enabled
                display_name = f"{model_name}_thinking" if is_thinking else model_name

                csv_row = {
                    "model_name": display_name,
                    "average_time": result.get("average_time", 0.0),
                    "general_average": result.get("general_average", 0.0),
                    "final_average": result.get("final_average", 0.0),
                    "ultimaboleta_average": result.get("ultimaboleta_average", 0.0),
                    "boletasimpagas_average": result.get("boletasimpagas_average", 0.0),
                    "saldo_average": result.get("saldo_average", 0.0),
                }
                csv_data.append(csv_row)

            results_df = pd.DataFrame(csv_data)
            output_file = "performance_results.csv"
            results_df.to_csv(output_file, index=False)
        except Exception as e:
            logger.error(f"Could not save results to CSV: {e}")

    finally:
        pass


if __name__ == "__main__":
    main()
