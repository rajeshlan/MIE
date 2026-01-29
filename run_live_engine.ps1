cd "E:\Rajesh\Projects\market_intelligence_engine"

$env:CONFIRM_LIVE_TRADING="1"
$env:FORCE_PAPER="1"

.\.venv\Scripts\Activate.ps1
python main.py --live
