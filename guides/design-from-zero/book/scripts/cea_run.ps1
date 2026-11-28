# Runs the City Energy Analyst workflow for one scenario folder made by cea_scenario.py.
#   pwsh cea_run.ps1 -Scenario <folder> -Weather <epw file>
param([string]$Scenario, [string]$Weather)
$c = "C:\Program Files\CityEnergyAnalyst\dependencies\micromamba\envs\cea"
$env:PATH = "$c;$c\Library\bin;$c\Scripts;$env:PATH"
$cea = "$c\Scripts\cea.exe"
& $cea database-helper --scenario $Scenario --databases-path "$c\Lib\site-packages\cea\databases\CH"
& $cea weather-helper --scenario $Scenario --weather $Weather
& $cea archetypes-mapper --scenario $Scenario
& $cea radiation --scenario $Scenario
& $cea occupancy --scenario $Scenario
& $cea demand --scenario $Scenario
