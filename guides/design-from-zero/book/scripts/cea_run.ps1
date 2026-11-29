# Runs the City Energy Analyst workflow for one scenario folder made by cea_scenario.py.
#   pwsh cea_run.ps1 -Scenario <folder> -Weather <epw file>
param([string]$Scenario, [string]$Weather)
$c = "C:\Program Files\CityEnergyAnalyst\dependencies\micromamba\envs\cea"
$env:PATH = "$c;$c\Library\bin;$c\Scripts;$env:PATH"; $env:GDAL_DATA = "$c\Library\share\gdal"
# numba caches compiled functions beside the source; under Program Files that folder is read-only and demand stalls
$env:NUMBA_CACHE_DIR = "$env:LOCALAPPDATA\design_tutorial\numba_cache"
$cea = "$c\Scripts\cea.exe"
& $cea database-helper --scenario $Scenario --databases-path "$c\Lib\site-packages\cea\databases\CH"
& $cea weather-helper --scenario $Scenario --weather $Weather
& $cea archetypes-mapper --scenario $Scenario
& $cea radiation --scenario $Scenario --multiprocessing false
& $cea occupancy --scenario $Scenario
& $cea demand --scenario $Scenario --multiprocessing false
