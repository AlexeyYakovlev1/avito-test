import logging

from config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(), # вывод в консоль
        logging.FileHandler("app.log") # запись в файл
    ]
)

logger = logging.getLogger(settings.APP_TITLE)