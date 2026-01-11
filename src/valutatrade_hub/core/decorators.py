import functools
import logging
from typing import Any, Callable, Dict


def log_action(verbose: bool = False):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger("valutatrade")

            action = func.__name__.upper()
            log_data = {
                "action": action,
                "args": args,
                "kwargs": kwargs,
            }

            try:
                result = func(*args, **kwargs)
                log_data["result"] = "OK"
                if verbose and hasattr(result, "__dict__"):
                    log_data["result_data"] = result.__dict__

                logger.info(
                    f"{action} completed successfully - {_format_log_data(log_data)}"
                )
                return result

            except Exception as e:
                log_data["result"] = "ERROR"
                log_data["error_type"] = type(e).__name__
                log_data["error_message"] = str(e)

                logger.error(f"{action} failed - {_format_log_data(log_data)}")
                raise

        return wrapper

    return decorator


def _format_log_data(log_data: Dict[str, Any]) -> str:
    parts = []
    for key, value in log_data.items():
        if key == "args" and isinstance(value, tuple):
            parts.append(f"args_count={len(value)}")
        elif key == "kwargs" and isinstance(value, dict):
            parts.append(f"kwargs_count={len(value)}")
        elif key not in ["args", "kwargs"]:
            parts.append(f"{key}={value}")
    return " | ".join(parts)