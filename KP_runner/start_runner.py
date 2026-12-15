import logging
import os
from time import sleep

from KP_runner.engine.engine import Engine
from KP_runner.engine.jobs.initial_process import InitialProcess
from KP_runner.engine.sharepoint.sharepoint_manager import (
    SharePointConfig,
    SharePointManager,
)


logging.basicConfig(level=logging.DEBUG)

logging.getLogger("office365").setLevel(logging.INFO)
logging.getLogger("urllib3").setLevel(logging.INFO)


sharepoint_config = SharePointConfig(
    url="https://ncbj.sharepoint.com/sites/IDEA",
    username=os.environ["SHAREPOINT_USERNAME"],
    password=os.environ["SHAREPOINT_PASSWORD"],
    input_dir="Shared Documents/Projekty/ZEFIR_DANE/KPiK/automat",
)


sharepoint_manager = SharePointManager(sharepoint_config)

engine = Engine(max_workers=20)

while True:
    try:
        initial_process = InitialProcess(sharepoint_manager)

        engine.run([initial_process])
    except Exception as e:
        logging.exception(e)
        sleep(300)
