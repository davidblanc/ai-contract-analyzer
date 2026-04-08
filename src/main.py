import argparse
import json
import os
import time

from dotenv import load_dotenv
from langfuse import Langfuse
from pydantic import ValidationError

from src.image_parser import parse_contract_image
from src.agents.contextualization_agent import ContextualizationAgent
from src.agents.extraction_agent import ExtractionAgent
from src.models import ContractChangeOutput

load_dotenv()


def run_pipeline(original_path: str, amendment_path: str) -> ContractChangeOutput:
    """Execute the full contract comparison pipeline.

    Args:
        original_path: Path to the original contract image.
        amendment_path: Path to the amendment image.

    Returns:
        Validated ContractChangeOutput with all identified changes.
    """
    # Langfuse v4: initialize with base_url (not host)
    langfuse = Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        base_url=os.getenv("LANGFUSE_BASE_URL"),
    )

    # Langfuse v4: context-manager based tracing (no .trace() / .span() / .end())
    # The root observation acts as the trace; nested observations are child spans.
    try:
        with langfuse.start_as_current_observation(
            name="contract-analysis",
            input={"original_path": original_path, "amendment_path": amendment_path},
        ) as root_span:
            try:
                # --- Step 1: Parse original contract ---
                with root_span.start_as_current_observation(
                    name="parse_original_contract",
                    input={"path": original_path},
                ) as span_original:
                    t0 = time.time()
                    original_result = parse_contract_image(original_path)
                    original_text = original_result.text
                    span_original.update(
                        output={"text_preview": original_text[:300]},
                        metadata={
                            "latency_ms": round((time.time() - t0) * 1000),
                            "tokens": original_result.tokens,
                        },
                    )

                # --- Step 2: Parse amendment ---
                with root_span.start_as_current_observation(
                    name="parse_amendment_contract",
                    input={"path": amendment_path},
                ) as span_amendment:
                    t0 = time.time()
                    amendment_result = parse_contract_image(amendment_path)
                    amendment_text = amendment_result.text
                    span_amendment.update(
                        output={"text_preview": amendment_text[:300]},
                        metadata={
                            "latency_ms": round((time.time() - t0) * 1000),
                            "tokens": amendment_result.tokens,
                        },
                    )

                # --- Step 3: Contextualization agent ---
                with root_span.start_as_current_observation(
                    name="contextualization_agent",
                    input={
                        "original_length": len(original_text),
                        "amendment_length": len(amendment_text),
                    },
                ) as span_ctx:
                    t0 = time.time()
                    context_map = ContextualizationAgent().run(original_text, amendment_text)
                    span_ctx.update(
                        output={"context_map_preview": context_map[:500]},
                        metadata={"latency_ms": round((time.time() - t0) * 1000)},
                    )

                # --- Step 4: Extraction agent ---
                with root_span.start_as_current_observation(
                    name="extraction_agent",
                    input={"context_map_length": len(context_map)},
                ) as span_ext:
                    t0 = time.time()
                    result: ContractChangeOutput = ExtractionAgent().run(
                        context_map, original_text, amendment_text
                    )
                    # Explicit Pydantic validation — ensures output integrity before returning
                    result = ContractChangeOutput.model_validate(result.model_dump())
                    span_ext.update(
                        output=result.model_dump(),
                        metadata={"latency_ms": round((time.time() - t0) * 1000)},
                    )

                root_span.update(output=result.model_dump())
                return result

            except (FileNotFoundError, ValueError) as e:
                root_span.update(
                    output={"error": str(e)},
                    metadata={"status": "error"},
                )
                raise
            except ValidationError as e:
                root_span.update(
                    output={"error": "Pydantic validation failed", "details": str(e)},
                    metadata={"status": "error"},
                )
                raise RuntimeError(f"Output validation failed: {e}") from e
    finally:
        langfuse.flush()


def main():
    parser = argparse.ArgumentParser(
        description="Compare a contract with its amendment and extract all legal changes."
    )
    parser.add_argument("original", help="Path to the original contract image (JPEG/PNG)")
    parser.add_argument("amendment", help="Path to the amendment image (JPEG/PNG)")
    args = parser.parse_args()

    print(f"\n Analyzing contracts...")
    print(f"  Original : {args.original}")
    print(f"  Amendment: {args.amendment}\n")

    result = run_pipeline(args.original, args.amendment)

    print(" Analysis complete. Result:\n")
    print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
