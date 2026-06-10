"""
CLI module.
Presentation layer.
"""

import os
import re
import sys
import argparse
from typing import List, Optional

from rich.console import Console
from rich.panel import panel
from rich.prompt import prompt
from rich.progress import Progress, SpinnerColumn, TextColumn

from gb_input_generator.presentation.rich_logger import RichLogger
    

