import logging
from logging.config import dictConfig


def setup_logging() -> None:
    dictConfig(
        {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                }
            },
            'handlers': {
                'default': {
                    'level': 'INFO',
                    'formatter': 'standard',
                    'class': 'logging.StreamHandler',
                }
            },
            'root': {'handlers': ['default'], 'level': 'INFO'},
        }
    )
    logging.getLogger('passlib').setLevel(logging.WARNING)
