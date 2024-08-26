import pathlib

# Project directory
ROOT_DIR = pathlib.Path(__file__).parent.parent.parent

CONFIG_DIR = ROOT_DIR / "config"

RESOURCES_DIR = ROOT_DIR / "resources"
RESOURCES_FILES_DIR = RESOURCES_DIR / "files"
RESOURCES_IMAGES_DIR = RESOURCES_DIR / "images"
RESOURCES_LARGE_IMAGES_DIR = RESOURCES_DIR / "large_files"
RESOURCES_SCHEMA_DIR = RESOURCES_DIR / "schema"
RESOURCES_YAML_DIR = RESOURCES_DIR / "yaml"
RESOURCES_PEM_DIR = RESOURCES_DIR / "pem"

# Project structure
PROJECT_NAME = str(ROOT_DIR).split("/")[-1]
PYTHON_CONFIG_LOG = "pythonConfig"
BENCHMARK_DIR = ROOT_DIR / ".benchmark"  # Using for benchmark
INVALID_DIR = ROOT_DIR / ".invalid_data"  # Using for invalid data
JENKINS_REPORTS = ROOT_DIR / ".jenkins_reports"  # Using for jenkins report data
PRE_DATA_DIR = ROOT_DIR / ".pre_data"  # Using for pre data
