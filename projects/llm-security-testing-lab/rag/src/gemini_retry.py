import time


def generate_with_retry(
    client,
    model: str,
    prompt: str,
    max_attempts: int = 3,
    sleep=time.sleep,
):
    """Generate content with bounded retries for HTTP 503 and 504."""

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")

    for attempt in range(max_attempts):
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt,
            )

        except Exception as error:
            error_text = str(error)
            retryable = any(
                code in error_text for code in ("503", "504")
            )

            if not retryable or attempt == max_attempts - 1:
                raise

            wait_time = 2 ** (attempt + 1)
            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {wait_time} seconds..."
            )
            sleep(wait_time)

    raise RuntimeError("Gemini generation failed unexpectedly.")
