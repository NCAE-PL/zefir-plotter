import logging
import os.path
import tempfile
from concurrent.futures import wait
from pathlib import Path
from zipfile import ZipFile

import pyzefir
import zefir_analytics
from pyzefir.utils.config_parser import ConfigLoader

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.sharepoint.sharepoint_manager import SharePointManager


_logger = logging.getLogger(__name__)


class OutputCompressor(JobInterface):

    def __init__(self, dependencies: "list[JobInterface]" = None):
        super().__init__(f"Dir compressor for output", dependencies=dependencies)

    def _run_job(self) -> None:
        out_dir = ConfigLoader(Path("config.ini")).load().output_path

        with ZipFile("output.zip", "w") as zipf:
            for root, dirs, files in os.walk(out_dir):
                for file in files:
                    zipf.write(
                        os.path.join(root, file),
                        os.path.relpath(os.path.join(root, file), out_dir),
                    )

        _logger.info(f"Output folder compressed to output.zip")
