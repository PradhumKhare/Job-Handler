import logging
import sys

logger = logging.getLogger("job_queue")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | job_id=%(job_id)s | trace_id=%(trace_id)s | %(message)s"
)
handler.setFormatter(formatter)
logger.handlers = [handler]


def log_event(level: str, message: str, job_id: str = "-", trace_id: str = "-"):
    extra = {"job_id": job_id, "trace_id": trace_id}
    if level == "info":
        logger.info(message, extra=extra)
    elif level == "error":
        logger.error(message, extra=extra)
    else:
        logger.debug(message, extra=extra)
