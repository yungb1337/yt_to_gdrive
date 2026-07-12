import logging
import datetime
from .config import config

def setup_logger():
    # Create logger
    logger = logging.getLogger("yt_to_gdrive")
    
    if config.verbose:
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.INFO)

    # Avoid duplicate logs if setup_logger is called multiple times
    if not logger.handlers:
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.DEBUG if config.verbose else logging.INFO)
        console_formatter = logging.Formatter('[%(levelname)s] %(message)s')
        ch.setFormatter(console_formatter)
        logger.addHandler(ch)

        # File handler
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file = config.logs_dir / f"sync_{timestamp}.log"
        
        fh = logging.FileHandler(log_file, encoding='utf-8')
        fh.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')
        fh.setFormatter(file_formatter)
        logger.addHandler(fh)

    return logger

logger = setup_logger()
