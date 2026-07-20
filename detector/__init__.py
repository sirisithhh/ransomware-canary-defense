# detector/__init__.py
from .canary_generator import place_canary_files, load_canary_manifest
from .monitor          import CanaryMonitor
from .process_killer   import find_simulator_pid, kill_process
from .alert_system     import print_alert, generate_incident_report
