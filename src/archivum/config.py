"""
Configuration model for archivum.
"""
import logging
from pathlib import Path
import shutil
from typing import List, Literal, Optional, Dict
from pydantic import BaseModel, Field, ConfigDict, ValidationError
import yaml
from . import GLOBAL_CONFIG

logger = logging.getLogger(__name__)


def _get_config_diff(current: dict, base: dict) -> dict:
    """
    Returns a dict containing only keys from 'current' that are
    different from or missing in 'base'. Handles nested dicts recursively.
    """
    diff = {}
    for key, value in current.items():
        # Case 1: Key does not exist in base -> New setting, must save.
        if key not in base:
            diff[key] = value
            continue

        base_value = base[key]

        # Case 2: Both are dicts -> Recurse to find partial overrides.
        if isinstance(value, dict) and isinstance(base_value, dict):
            nested_diff = _get_config_diff(value, base_value)
            if nested_diff:
                diff[key] = nested_diff

        # Case 3: Values differ -> Override, must save.
        elif value != base_value:
            diff[key] = value

        # Case 4: Values are identical -> Do nothing (inherit from site).

    return diff


class Configurator(BaseModel):
    model_config = ConfigDict(
        # make model immutable (no attribute reassignment)
        frozen=True,
        extra="forbid"        # strict by default
    )
    # lib  specific
    name: str = Field(description="Human-readable name of the library.")
    description: str = Field("", description="Optional longer description.")
    bibtex_file: str = Field(..., description="Name of BibTeX output file, created as a link, in addition to saving in library folder.")
    # global
    debug_mode: bool = Field(description="Toggle for debug mode.")
    default_library: str = Field(description="The default library name.")
    debug_dir: Path = Field(description="Directory path for debug output.")
    doc_store_lib: str = Field(description="Library name for document storage.")
    full_text_lib: str = Field(description="Library name for full-text storage.")
    theme: str = Field(description="UI theme setting (e.g., system, light, dark).")
    ref_columns: Optional[List[str]] = Field(default_factory=list, description="List of fields to include in reference output.")
    enhancement_strategies: Dict[str, str] = Field(
        default_factory=lambda: {
            'year': 'mode',
            'journal': 'longest',
            'default': 'longest'
        }
    )
    enhancement_cutoff_score: float = 75.0
    enhancement_tag_regex: str = r'[a-z]*$'
    file_formats: List[str] = Field(["*.pdf"], description="Glob patterns for acceptable file types. NOT PLUGGED IN!")
    full_text: bool = Field(True, description="Whether to extract and store full text from PDFs.")
    extractor: Literal["pdftotext", "pymupdf"] = Field("pdftotext", description="PDF text extraction backend.")
    hash_workers: int = Field(4, ge=1, description="Number of threads to use for hashing.")
    last_indexed: int = Field(0, description="Timestamp of the last full-text index operation")
    timezone: str = Field("Europe/London", description="Timezone to use for timestamp parsing and display")
    tablefmt: str = Field("mixed_grid", description="Table format for display (see tabulate).")
    max_table_inch_width: int = Field(12, gt=0, description="Maximum width for table display in inches.")
    editor_command: str = Field("subl", description="Command to open the text editor (e.g., 'subl' or path to exe).")
    pdf_viewer_command: Optional[str] = Field(None, description="Command to open PDFs (e.g., 'SumatraPDF'). None uses system default.")
    ddjvu_command: str = Field("ddjvu", description="Path to the ddjvu executable.")
    tag_name_mapper: dict[str, str] = Field(default_factory=dict,
        description="Optional mapping of longer names to abbreviations, eg to map Casualty Actuarial Society to CAS. (Used!)")
    read_half_life_days: float = Field(30.0, gt=0,
        description="Half-life in days of a read's weight in the Read blend: one doubling of reads is worth this many days of recency.")
    doi_audit_refresh_days: int = Field(30, gt=0,
        description="Days before a citation count collected by the DOI audit is stale and fetched again.")
    doi_audit_search_days: int = Field(180, gt=0,
        description="Days before the DOI audit searches again for the DOI of a reference it has already searched for.")
    contact_email: str = Field("",
        description="Sent to Crossref and OpenAlex in the User-Agent and as mailto, which is how both identify a polite caller. Empty sends neither.")
    watch_dirs: List[str] = Field(default_factory=list,
        description="Folders watched for new PDFs, each without its subfolders; a new one is offered on the Ingest page. Empty watches nothing.")
    watch_open_browser: bool = Field(False,
        description="Open the Ingest page in the browser when a watched folder receives a new PDF. Only useful when the server runs in the desktop session of the machine in front of you; a Windows service has no access to the desktop.")
    owner_author_pattern: str = Field("",
        description="Regex matched against author for the Query page's Mine button (the library owner's own works). Empty disables Mine.")

    def write_template(self, path: Path):
        """Generate a clean default config file at the given path."""
        path = Path(path)
        # Use mode='json' to ensure Path objects are converted to strings for YAML
        yaml_str = yaml.dump(self.model_dump(mode='json'), sort_keys=False)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml_str, encoding="utf-8")

    def save(self, config_path: Path, backup: bool = True) -> None:
        """
        Saves the configuration to config.yaml, writing ONLY values that differ
        from the global defaults.

        Args:
            config_path (Path): The folder containing the library configuration.
            backup (bool): If True, creates a .bak copy of the existing config.
        """
        file_path = config_path / "config.yaml"

        # 1. Use GLOBAL_CONFIG for comparison
        site_defaults = GLOBAL_CONFIG

        # 2. Calculate Diff (Current vs Global)
        # We only want to save specific overrides, not the whole blob.
        # Use mode='json' to ensure Path objects are converted to strings for YAML
        current_data = self.model_dump(mode='json')
        data_to_save = _get_config_diff(current_data, site_defaults)

        # 3. Handle Backup
        # A real copy: a hardlink would share the inode that open("w") then
        # truncates in place, leaving no backup at all.
        if backup and file_path.exists():
            shutil.copy2(file_path, config_path / 'config.bak')

        # 4. Write Minimal Config
        with file_path.open("w", encoding="utf-8") as f:
            yaml.safe_dump(
                data_to_save,
                f,
                sort_keys=False,
                default_flow_style=False,
                width=100,
                indent=2
            )


def _deep_merge(base: dict, overrides: dict) -> dict:
    """
    Recursively merges 'overrides' into 'base'.
    """
    for key, value in overrides.items():
        if isinstance(value, dict) and key in base and isinstance(base[key], dict):
            base[key] = _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def load_configuration(lib_path: Path, **overrides) -> Configurator:
    """
    Load library config combining global defaults, library and kw overrides.
    """
    config = {}

    # Level 1: Global Config (replaces site-config)
    config = _deep_merge(config, GLOBAL_CONFIG)

    # Level 2: Library Overrides
    lib_path_full = lib_path / "config.yaml"
    if lib_path_full.exists():
        with open(lib_path_full, 'r') as f:
            lib_config = yaml.safe_load(f) or {}
            config = _deep_merge(config, lib_config)

    # Level 3: kw arguments
    config = _deep_merge(config, overrides)

    try:
        return Configurator(**config)
    except ValidationError as e:
        # Check if this is an "extra forbidden" error
        allowed_fields = set(Configurator.model_fields.keys())
        input_keys = set(config.keys())
        extra_keys = input_keys - allowed_fields

        if extra_keys:
            print("-" * 60)
            print(f"WARNING: Legacy or extra configuration fields found in {lib_path_full}:")
            for k in extra_keys:
                print(f"  - {k}: {config[k]}")
            print("These fields will be ignored. Run 'save' to clean up the config file.")
            print("-" * 60)

            # Filter and try again
            filtered_config = {k: v for k, v in config.items() if k in allowed_fields}
            try:
                return Configurator(**filtered_config)
            except ValidationError as e2:
                print(e2)
                raise ValueError(f"Failed to load config {lib_path} even after filtering legacy fields.") from e2
        else:
            print(e)
            raise ValueError(f"Failed to load config {lib_path}") from e
    except OSError as e:
        print(e)
        raise ValueError(f"Failed to load config {lib_path}") from e
